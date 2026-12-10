import React, { useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { useAppStore } from '../../store/AppStoreContext';
import { addressesApi, type AddressDto } from '../../lib/api/addresses';
import { profileApi, type DeletionRequestResponse } from '../../lib/api/profile';
import { ApiClientError } from '../../lib/api/client';
import { isDemoMode } from '../../lib/api/config';
import { Address } from '../../types';
import { Button } from '../../components/ui/Button';
import { ErrorState } from '../../components/ui/ErrorState';
import { Input } from '../../components/ui/Input';
import { Modal } from '../../components/ui/Modal';
import { ConfirmDialog } from '../../components/ui/ConfirmDialog';
import { Skeleton } from '../../components/ui/Skeleton';
import { useToast } from '../../components/ui/Toast';
import {
  Plus,
  Trash2,
  Edit2,
  ChevronRight,
  MapPin,
  Check,
} from 'lucide-react';

const profileSchema = z.object({
  name: z.string().min(2, 'Name must be at least 2 characters'),
  mobile: z.string().regex(/^[6-9]\d{9}$/, 'Must be a valid 10-digit Indian mobile number'),
  email: z.string().email('Valid email address required').optional().or(z.literal('')),
});

const addressModalSchema = z.object({
  name: z.string().min(2, 'Name is required'),
  mobile: z.string().regex(/^[6-9]\d{9}$/, 'Valid 10-digit mobile required'),
  line: z.string().min(5, 'Flat / House / Building details required'),
  locality: z.string().min(3, 'Locality required'),
  city: z.string().min(2, 'City required'),
  pinCode: z.string().regex(/^\d{6}$/, 'Valid 6-digit PIN code required'),
  deliveryNote: z.string().optional(),
});

type ProfileFormData = z.infer<typeof profileSchema>;
type AddressModalFormData = z.infer<typeof addressModalSchema>;

function mapAddressDto(dto: AddressDto): Address {
  return {
    id: dto.id,
    name: dto.recipient_name,
    mobile: dto.phone,
    line: dto.line1,
    locality: dto.locality,
    city: dto.city,
    pinCode: dto.pincode,
    deliveryNote: dto.delivery_note ?? undefined,
    isDefault: dto.is_default,
  };
}

export const ProfilePage: React.FC = () => {
  const demoMode = isDemoMode();
  const navigate = useNavigate();
  const { currentCustomer, dispatch } = useAppStore();
  const toast = useToast();

  const [apiAddresses, setApiAddresses] = useState<Address[]>([]);
  const [apiProfile, setApiProfile] = useState<{ name: string; phone: string } | null>(null);
  const [loading, setLoading] = useState(!demoMode);
  const [error, setError] = useState<string | null>(null);
  const [retryTick, setRetryTick] = useState(0);

  const [isAddressModalOpen, setIsAddressModalOpen] = useState(false);
  const [editingAddress, setEditingAddress] = useState<Address | null>(null);
  const [deleteTargetId, setDeleteTargetId] = useState<string | null>(null);
  const [isDeleteAccountModalOpen, setIsDeleteAccountModalOpen] = useState(false);
  const [deletionSubmitting, setDeletionSubmitting] = useState(false);
  const [deletionResult, setDeletionResult] = useState<DeletionRequestResponse | null>(null);
  const [deletionRequests, setDeletionRequests] = useState<DeletionRequestResponse[]>([]);
  const [selectedDeletionDetail, setSelectedDeletionDetail] = useState<DeletionRequestResponse | null>(null);
  const [deletionError, setDeletionError] = useState<string | null>(null);
  const [profileSaveError, setProfileSaveError] = useState<string | null>(null);

  // Profile Form
  const {
    register: registerProfile,
    handleSubmit: handleSubmitProfile,
    reset: resetProfileForm,
    formState: { errors: profileErrors, isDirty: isProfileDirty },
  } = useForm<ProfileFormData>({
    resolver: zodResolver(profileSchema),
    defaultValues: {
      name: demoMode ? currentCustomer.name : '',
      mobile: demoMode ? currentCustomer.mobile : '',
      email: demoMode ? currentCustomer.email || '' : '',
    },
  });

  useEffect(() => {
    if (demoMode) return;
    let cancelled = false;
    async function load() {
      setLoading(true);
      setError(null);
      try {
        const [me, addrs, delReqs] = await Promise.all([
          profileApi.getMe(),
          addressesApi.list(),
          profileApi.listDeletionRequests().catch(() => [] as DeletionRequestResponse[]),
        ]);
        if (!cancelled) {
          setApiProfile({ name: me.name, phone: me.phone });
          resetProfileForm({
            name: me.name,
            mobile: me.phone,
            email: me.email || '',
          });
          setApiAddresses(addrs.map(mapAddressDto));
          setDeletionRequests(Array.isArray(delReqs) ? delReqs : []);
        }
      } catch (err) {
        if (!cancelled) {
          if (err instanceof ApiClientError && err.status === 401) {
            navigate('/login', { replace: true });
            return;
          }
          setError(err instanceof Error ? err.message : 'Failed to load profile');
        }
      } finally {
        if (!cancelled) {
          setLoading(false);
        }
      }
    }
    load();
    return () => {
      cancelled = true;
    };
  }, [demoMode, navigate, resetProfileForm, retryTick]);

  // Address Modal Form
  const {
    register: registerAddress,
    handleSubmit: handleSubmitAddress,
    reset: resetAddressForm,
    formState: { errors: addressErrors },
  } = useForm<AddressModalFormData>({
    resolver: zodResolver(addressModalSchema),
  });

  const displayedAddresses = demoMode ? currentCustomer.addresses : apiAddresses;

  const onSaveProfile = async (data: ProfileFormData) => {
    if (demoMode) {
      dispatch({
        type: 'UPDATE_CUSTOMER_PROFILE',
        payload: {
          name: data.name,
          mobile: data.mobile,
          email: data.email || undefined,
        },
      });
      toast.success('Profile Saved', 'Customer information updated successfully.');
      return;
    }

    setProfileSaveError(null);
    try {
      const updated = await profileApi.updateMe({
        name: data.name,
        phone: data.mobile,
        email: data.email || undefined,
      });
      setApiProfile({ name: updated.name, phone: updated.phone });
      resetProfileForm({
        name: updated.name,
        mobile: updated.phone,
        email: updated.email || '',
      });
      toast.success('Profile Saved', 'Customer information updated successfully.');
    } catch (err) {
      const msg = err instanceof Error ? err.message : 'Unable to save profile.';
      setProfileSaveError(msg);
      toast.error('Update Failed', msg);
    }
  };

  const handleOpenAddAddress = () => {
    setEditingAddress(null);
    resetAddressForm({
      name: demoMode ? currentCustomer.name : (apiProfile?.name || ''),
      mobile: demoMode ? currentCustomer.mobile : (apiProfile?.phone || ''),
      city: demoMode ? 'Gurugram' : '',
      pinCode: demoMode ? '122002' : '',
      line: '',
      locality: '',
      deliveryNote: '',
    });
    setIsAddressModalOpen(true);
  };

  const handleOpenEditAddress = (addr: Address) => {
    setEditingAddress(addr);
    resetAddressForm({
      name: addr.name,
      mobile: addr.mobile,
      line: addr.line,
      locality: addr.locality,
      city: addr.city,
      pinCode: addr.pinCode,
      deliveryNote: addr.deliveryNote || '',
    });
    setIsAddressModalOpen(true);
  };

  const onSaveAddress = async (data: AddressModalFormData) => {
    if (demoMode) {
      if (editingAddress) {
        dispatch({
          type: 'UPDATE_CUSTOMER_ADDRESS',
          payload: {
            ...editingAddress,
            ...data,
          },
        });
        toast.success('Address Updated');
      } else {
        dispatch({
          type: 'ADD_CUSTOMER_ADDRESS',
          payload: {
            ...data,
            isDefault: currentCustomer.addresses.length === 0,
          },
        });
        toast.success('Address Added');
      }
      setIsAddressModalOpen(false);
      return;
    }

    try {
      if (editingAddress) {
        const updated = await addressesApi.update(editingAddress.id, {
          recipient_name: data.name,
          phone: data.mobile,
          line1: data.line,
          locality: data.locality,
          city: data.city,
          pincode: data.pinCode,
          delivery_note: data.deliveryNote || undefined,
        });
        setApiAddresses((prev) =>
          prev.map((a) => (a.id === updated.id ? mapAddressDto(updated) : a))
        );
        toast.success('Address Updated');
      } else {
        const created = await addressesApi.create({
          recipient_name: data.name,
          phone: data.mobile,
          line1: data.line,
          locality: data.locality,
          city: data.city,
          pincode: data.pinCode,
          delivery_note: data.deliveryNote || undefined,
          is_default: apiAddresses.length === 0,
        });
        setApiAddresses((prev) => [...prev, mapAddressDto(created)]);
        toast.success('Address Added');
      }
      setIsAddressModalOpen(false);
    } catch (err) {
      toast.error('Address Error', err instanceof Error ? err.message : 'Unable to save address.');
    }
  };

  const handleSetDefault = async (id: string) => {
    if (demoMode) {
      dispatch({ type: 'SET_DEFAULT_ADDRESS', payload: id });
      toast.success('Default Address Updated');
      return;
    }
    try {
      await addressesApi.update(id, { is_default: true });
      setApiAddresses((prev) =>
        prev.map((a) => ({ ...a, isDefault: a.id === id }))
      );
      toast.success('Default Address Updated');
    } catch (err) {
      toast.error('Update Failed', err instanceof Error ? err.message : 'Unable to set default.');
    }
  };

  const handleConfirmDelete = async () => {
    if (!deleteTargetId) return;
    if (demoMode) {
      dispatch({ type: 'DELETE_CUSTOMER_ADDRESS', payload: deleteTargetId });
      setDeleteTargetId(null);
      toast.info('Address Deleted');
      return;
    }
    try {
      await addressesApi.remove(deleteTargetId);
      const refreshed = await addressesApi.list();
      setApiAddresses(refreshed.map(mapAddressDto));
      setDeleteTargetId(null);
      toast.info('Address Deleted');
    } catch (err) {
      toast.error('Delete Failed', err instanceof Error ? err.message : 'Unable to delete address.');
    }
  };

  if (!demoMode && loading) {
    return (
      <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <Skeleton className="h-72 w-full rounded-card" />
      </div>
    );
  }

  if (!demoMode && error) {
    return (
      <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-12">
        <ErrorState message={error} onRetry={() => setRetryTick((t) => t + 1)} />
      </div>
    );
  }

  return (
    <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-8 pb-20">
      {/* Header */}
      <div>
        <nav className="flex items-center gap-1.5 text-xs text-muted mb-2 font-mono">
          <Link to="/" className="hover:text-forest transition-colors">
            Home
          </Link>
          <ChevronRight className="w-3.5 h-3.5 text-muted/60" />
          <Link to="/account" className="hover:text-forest transition-colors">
            Account
          </Link>
          <ChevronRight className="w-3.5 h-3.5 text-muted/60" />
          <span className="font-semibold text-ink">Profile &amp; Addresses</span>
        </nav>
        <h1 className="font-heading text-3xl sm:text-4xl font-normal text-ink">
          Profile &amp; Delivery Addresses
        </h1>
        <p className="text-sm text-muted mt-1">
          Manage personal contact details and saved doorstep addresses.
        </p>
      </div>

      {/* 1. Profile Details Card */}
      <section className="bg-white rounded-card border border-line p-6 space-y-6">
        <div>
          <h3 className="font-heading text-lg font-normal text-ink">
            Personal Details
          </h3>
          <p className="text-xs text-muted mt-0.5">
            Used for delivery updates, receipts, and order coordination.
          </p>
        </div>

        <form onSubmit={handleSubmitProfile(onSaveProfile)} className="space-y-4">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <Input
              label="Full Name"
              {...registerProfile('name')}
              error={profileErrors.name?.message}
              required
            />
            <Input
              label="Mobile Number"
              {...registerProfile('mobile')}
              error={profileErrors.mobile?.message}
              required
            />
          </div>

          <Input
            label="Email Address (Optional)"
            placeholder="For invoice and order receipts"
            {...registerProfile('email')}
            error={profileErrors.email?.message}
          />

          {profileSaveError && (
            <div
              role="alert"
              className="text-xs text-red bg-red/5 border border-red/20 rounded-[8px] px-3 py-2"
            >
              {profileSaveError}
            </div>
          )}

          <div className="flex justify-end pt-2">
            <Button
              type="submit"
              variant="primary"
              size="sm"
              disabled={!isProfileDirty}
            >
              Save Profile Changes
            </Button>
          </div>
        </form>
      </section>

      {/* 2. Saved Addresses Card */}
      <section className="bg-white rounded-card border border-line p-6 space-y-6">
        <div className="flex items-center justify-between">
          <div>
            <h3 className="font-heading text-lg font-normal text-ink">
              Saved Addresses
            </h3>
            <p className="text-xs text-muted mt-0.5">
              Select or edit delivery locations for morning dispatches.
            </p>
          </div>
          <Button
            variant="outline"
            size="sm"
            onClick={handleOpenAddAddress}
            icon={<Plus className="w-3.5 h-3.5" />}
          >
            Add Address
          </Button>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          {displayedAddresses.map((addr) => (
            <div
              key={addr.id}
              className={`p-5 rounded-card border text-xs flex flex-col justify-between space-y-3 transition-colors ${
                addr.isDefault
                  ? 'border-forest bg-mint/15'
                  : 'border-line bg-white'
              }`}
            >
              <div className="space-y-1.5">
                <div className="flex items-center justify-between">
                  <span className="font-semibold text-ink text-sm">{addr.name}</span>
                  {addr.isDefault && (
                    <span className="text-[10px] bg-forest text-white px-2 py-0.5 rounded-full font-mono uppercase tracking-wider">
                      Default
                    </span>
                  )}
                </div>
                <p className="text-muted leading-relaxed">
                  {addr.line}, {addr.locality}, {addr.city} – {addr.pinCode}
                </p>
                <p className="text-ink font-mono text-[11px] pt-1">
                  Ph: {addr.mobile}
                </p>
                {addr.deliveryNote && (
                  <p className="text-[11px] text-muted italic">
                    Note: {addr.deliveryNote}
                  </p>
                )}
              </div>

              <div className="flex items-center justify-between pt-3 border-t border-line/60">
                {!addr.isDefault ? (
                  <button
                    onClick={() => handleSetDefault(addr.id)}
                    className="text-forest text-xs font-semibold hover:underline"
                  >
                    Set as Default
                  </button>
                ) : (
                  <div className="flex items-center gap-1 text-forest text-[11px] font-semibold">
                    <Check className="w-3 h-3" /> Default destination
                  </div>
                )}

                <div className="flex items-center gap-1">
                  <button
                    onClick={() => handleOpenEditAddress(addr)}
                    className="p-1.5 rounded-[8px] text-muted hover:text-forest hover:bg-cream transition-colors"
                    title="Edit address"
                  >
                    <Edit2 className="w-3.5 h-3.5" />
                  </button>
                  <button
                    onClick={() => setDeleteTargetId(addr.id)}
                    className="p-1.5 rounded-[8px] text-muted hover:text-red hover:bg-red/10 transition-colors"
                    title="Delete address"
                  >
                    <Trash2 className="w-3.5 h-3.5" />
                  </button>
                </div>
              </div>
            </div>
          ))}
        </div>
      </section>

      {/* Add / Edit Address Modal */}
      <Modal
        isOpen={isAddressModalOpen}
        onClose={() => setIsAddressModalOpen(false)}
        title={editingAddress ? 'Edit Delivery Address' : 'Add New Delivery Address'}
      >
        <form onSubmit={handleSubmitAddress(onSaveAddress)} className="space-y-4">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <Input
              label="Contact Name"
              {...registerAddress('name')}
              error={addressErrors.name?.message}
              required
            />
            <Input
              label="Contact Mobile"
              {...registerAddress('mobile')}
              error={addressErrors.mobile?.message}
              required
            />
          </div>

          <Input
            label="Flat / House / Street Address"
            {...registerAddress('line')}
            error={addressErrors.line?.message}
            required
          />

          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
            <Input
              label="Locality"
              {...registerAddress('locality')}
              error={addressErrors.locality?.message}
              required
            />
            <Input
              label="City"
              {...registerAddress('city')}
              error={addressErrors.city?.message}
              required
            />
            <Input
              label="PIN Code"
              {...registerAddress('pinCode')}
              error={addressErrors.pinCode?.message}
              required
            />
          </div>

          <Input
            label="Delivery Instructions (Optional)"
            placeholder="e.g. Leave with security guard, ring bell once"
            {...registerAddress('deliveryNote')}
          />

          <div className="flex gap-2 justify-end pt-3">
            <Button
              type="button"
              variant="outline"
              size="sm"
              onClick={() => setIsAddressModalOpen(false)}
            >
              Cancel
            </Button>
            <Button type="submit" variant="primary" size="sm">
              Save Address
            </Button>
          </div>
        </form>
      </Modal>

      {/* Delete Address Confirm Dialog */}
      <ConfirmDialog
        isOpen={Boolean(deleteTargetId)}
        onClose={() => setDeleteTargetId(null)}
        onConfirm={handleConfirmDelete}
        title="Delete Address?"
        description="Are you sure you want to remove this delivery destination from your account?"
        isDestructive={true}
      />

      {/* F09: Account Deletion Request (API mode only) */}
      {!demoMode && (
        <div className="bg-white rounded-card border border-red/30 p-6 space-y-3">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
            <div className="space-y-1">
              <h2 className="font-heading text-lg font-medium text-ink">
                Account Deletion
              </h2>
              <p className="text-xs text-muted leading-relaxed">
                Submit a request to permanently delete your Annapurna account and personal data.
              </p>
            </div>
            <Button
              type="button"
              variant="outline"
              size="sm"
              disabled={
                deletionSubmitting ||
                Boolean(deletionResult) ||
                deletionRequests.some((r) => r.status === 'pending')
              }
              isLoading={deletionSubmitting}
              className="border-red/40 text-red hover:bg-red/5 shrink-0"
              onClick={() => {
                setDeletionError(null);
                setIsDeleteAccountModalOpen(true);
              }}
            >
              Request account deletion
            </Button>
          </div>

          {deletionError && (
            <div
              role="alert"
              className="text-xs text-red bg-red/5 border border-red/20 rounded-[8px] px-3 py-2"
            >
              {deletionError}
            </div>
          )}

          {deletionResult && (
            <div
              role="status"
              className="text-xs text-forest bg-mint/40 border border-forest/20 rounded-[8px] px-3 py-2 space-y-0.5"
            >
              <div className="font-semibold">
                Deletion request submitted (Status: {deletionResult.status})
              </div>
              <div className="text-[11px] text-muted">
                Request ID: {deletionResult.request_id} • Submitted:{' '}
                {new Date(deletionResult.submitted_at).toLocaleString()}
                {deletionResult.resolved_at
                  ? ` • Resolved: ${new Date(deletionResult.resolved_at).toLocaleString()}`
                  : ''}
              </div>
            </div>
          )}

          {deletionRequests.length > 0 && (
            <div className="pt-2 border-t border-line space-y-2">
              <p className="text-xs font-medium text-ink">Deletion Request History</p>
              <div className="divide-y divide-line border border-line rounded-[8px]">
                {deletionRequests.map((req) => (
                  <div key={req.request_id} className="p-3 flex flex-wrap items-center justify-between gap-2 text-xs">
                    <div>
                      <p className="font-medium text-ink capitalize">Status: {req.status}</p>
                      <p className="text-[11px] text-muted">
                        Submitted: {new Date(req.submitted_at).toLocaleString()}
                        {req.resolved_at
                          ? ` • Resolved: ${new Date(req.resolved_at).toLocaleString()}`
                          : ''}
                      </p>
                    </div>
                    <Button
                      type="button"
                      variant="ghost"
                      size="sm"
                      onClick={async () => {
                        try {
                          const detail = await profileApi.getDeletionRequest(req.request_id);
                          setSelectedDeletionDetail(detail);
                        } catch (err) {
                          setDeletionError(
                            err instanceof Error ? err.message : 'Unable to load deletion request details.'
                          );
                        }
                      }}
                    >
                      View details
                    </Button>
                  </div>
                ))}
              </div>
            </div>
          )}

          {selectedDeletionDetail && (
            <div className="text-xs bg-cream/60 border border-line rounded-[8px] p-3 space-y-1">
              <p className="font-medium text-ink">
                Request <span className="font-mono">{selectedDeletionDetail.request_id}</span>
              </p>
              <p className="text-muted">
                Status: <span className="font-medium text-ink capitalize">{selectedDeletionDetail.status}</span>
              </p>
              <p className="text-muted">
                Submitted: {new Date(selectedDeletionDetail.submitted_at).toLocaleString()}
              </p>
              {selectedDeletionDetail.resolved_at && (
                <p className="text-muted">
                  Resolved: {new Date(selectedDeletionDetail.resolved_at).toLocaleString()}
                </p>
              )}
            </div>
          )}
        </div>
      )}

      <ConfirmDialog
        isOpen={isDeleteAccountModalOpen}
        onClose={() => {
          if (!deletionSubmitting) setIsDeleteAccountModalOpen(false);
        }}
        onConfirm={async () => {
          if (deletionSubmitting) return;
          setDeletionSubmitting(true);
          setDeletionError(null);
          try {
            const res = await profileApi.requestDeletion();
            setDeletionResult(res);
            setDeletionRequests((prev) =>
              prev.some((r) => r.request_id === res.request_id) ? prev : [res, ...prev]
            );
            setIsDeleteAccountModalOpen(false);
            toast.success(
              'Deletion Requested',
              `Request ${res.request_id} recorded (${res.status}).`
            );
          } catch (err) {
            const msg =
              err instanceof Error
                ? err.message
                : 'Unable to submit account deletion request.';
            setDeletionError(msg);
            setIsDeleteAccountModalOpen(false);
            toast.error('Request Failed', msg);
          } finally {
            setDeletionSubmitting(false);
          }
        }}
        title="Request Account Deletion?"
        description="This submits a formal deletion request for your account. Your local browser state will not be erased until processed."
        confirmText="Submit Deletion Request"
        isDestructive={true}
        isLoading={deletionSubmitting}
      />
    </div>
  );
};
