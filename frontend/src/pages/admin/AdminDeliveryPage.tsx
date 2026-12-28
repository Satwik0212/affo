import React, { useEffect, useState } from 'react';
import {
  serviceabilityApi,
  formatServiceabilityError,
  type AdminServiceablePincode,
} from '../../lib/api/serviceability';
import {
  deliveryApi,
  type AdminDeliverySlot,
} from '../../lib/api/delivery';
import { ApiClientError } from '../../lib/api/client';
import { isDemoMode } from '../../lib/api/config';
import { Link } from 'react-router-dom';
import { Button } from '../../components/ui/Button';
import { ErrorState } from '../../components/ui/ErrorState';
import { Skeleton } from '../../components/ui/Skeleton';
import { useToast } from '../../components/ui/Toast';
import { formatCurrency } from '../../lib/utils';
import { Clock, MapPin, Pencil, Trash2 } from 'lucide-react';

const PAGE_SIZE = 20;

const PinServiceabilitySection: React.FC = () => {
  const demoMode = isDemoMode();
  const toast = useToast();

  const [pincodes, setPincodes] = useState<AdminServiceablePincode[]>([]);
  const [loading, setLoading] = useState(!demoMode);
  const [error, setError] = useState<string | null>(null);
  const [isAuthError, setIsAuthError] = useState(false);
  const [searchQuery, setSearchQuery] = useState('');
  const [activeFilter, setActiveFilter] = useState<'all' | 'active' | 'inactive'>('all');
  const [offset, setOffset] = useState(0);
  const [hasNextPage, setHasNextPage] = useState(false);
  const [retryTick, setRetryTick] = useState(0);

  const [newPin, setNewPin] = useState('');
  const [newCity, setNewCity] = useState('');
  const [newState, setNewState] = useState('');
  const [newMinOrderRupees, setNewMinOrderRupees] = useState('0');
  const [newFeeRupees, setNewFeeRupees] = useState('0');
  const [newNotes, setNewNotes] = useState('');
  const [newActive, setNewActive] = useState(true);
  const [creating, setCreating] = useState(false);
  const [formError, setFormError] = useState<string | null>(null);

  const [editingId, setEditingId] = useState<string | null>(null);
  const [editCity, setEditCity] = useState('');
  const [editState, setEditState] = useState('');
  const [editMinOrderRupees, setEditMinOrderRupees] = useState('0');
  const [editFeeRupees, setEditFeeRupees] = useState('0');
  const [editNotes, setEditNotes] = useState('');
  const [savingEdit, setSavingEdit] = useState(false);
  const [editError, setEditError] = useState<string | null>(null);

  const [confirmDeleteId, setConfirmDeleteId] = useState<string | null>(null);
  const [deletingId, setDeletingId] = useState<string | null>(null);

  useEffect(() => {
    if (demoMode) return;
    let cancelled = false;
    async function load() {
      setLoading(true);
      setError(null);
      setIsAuthError(false);
      try {
        const res = await serviceabilityApi.listAdminPincodes({
          query: searchQuery || undefined,
          is_active:
            activeFilter === 'all' ? undefined : activeFilter === 'active',
          limit: PAGE_SIZE,
          offset,
        });
        if (!cancelled) {
          setPincodes(res.items);
          setHasNextPage(res.next_cursor !== null);
        }
      } catch (err) {
        if (!cancelled) {
          setIsAuthError(err instanceof ApiClientError && err.status === 401);
          setError(formatServiceabilityError(err, 'Failed to load serviceable PIN codes'));
        }
      } finally {
        if (!cancelled) setLoading(false);
      }
    }
    load();
    return () => {
      cancelled = true;
    };
  }, [demoMode, searchQuery, activeFilter, offset, retryTick]);

  const handleCreatePin = async (e: React.FormEvent) => {
    e.preventDefault();
    setFormError(null);
    const trimmedPin = newPin.trim();
    if (!/^\d{6}$/.test(trimmedPin)) {
      setFormError('Please enter a valid 6-digit PIN code.');
      return;
    }
    if (!newCity.trim() || !newState.trim()) {
      setFormError('City and state are required.');
      return;
    }
    setCreating(true);
    try {
      const created = await serviceabilityApi.createAdminPincode({
        pincode: trimmedPin,
        city: newCity.trim(),
        state: newState.trim(),
        is_active: newActive,
        min_order_minor: Math.max(0, Math.round((Number(newMinOrderRupees) || 0) * 100)),
        delivery_fee_minor: Math.max(0, Math.round((Number(newFeeRupees) || 0) * 100)),
        ...(newNotes.trim() ? { notes: newNotes.trim() } : {}),
      });
      setPincodes((prev) => [created, ...prev]);
      setNewPin('');
      setNewCity('');
      setNewState('');
      setNewMinOrderRupees('0');
      setNewFeeRupees('0');
      setNewNotes('');
      setNewActive(true);
      toast.success('PIN code added', `${created.pincode} (${created.city})`);
    } catch (err) {
      const msg = formatServiceabilityError(err, 'Unable to add PIN code');
      setFormError(msg);
      toast.error('Create PIN failed', msg);
    } finally {
      setCreating(false);
    }
  };

  const startEditing = (item: AdminServiceablePincode) => {
    setEditingId(item.id);
    setEditCity(item.city);
    setEditState(item.state);
    setEditMinOrderRupees(String(item.min_order_minor / 100));
    setEditFeeRupees(String(item.delivery_fee_minor / 100));
    setEditNotes(item.notes ?? '');
    setEditError(null);
    setConfirmDeleteId(null);
  };

  const handleSaveEdit = async (e: React.FormEvent, item: AdminServiceablePincode) => {
    e.preventDefault();
    if (!editCity.trim() || !editState.trim()) {
      setEditError('City and state are required.');
      return;
    }
    setSavingEdit(true);
    setEditError(null);
    try {
      const updated = await serviceabilityApi.updateAdminPincode(item.id, {
        city: editCity.trim(),
        state: editState.trim(),
        min_order_minor: Math.max(0, Math.round((Number(editMinOrderRupees) || 0) * 100)),
        delivery_fee_minor: Math.max(0, Math.round((Number(editFeeRupees) || 0) * 100)),
        notes: editNotes.trim() || null,
      });
      setPincodes((prev) => prev.map((p) => (p.id === updated.id ? updated : p)));
      setEditingId(null);
      toast.success('PIN updated', `${updated.pincode} (${updated.city})`);
    } catch (err) {
      const msg = formatServiceabilityError(err, 'Unable to update PIN code');
      setEditError(msg);
      toast.error('Update failed', msg);
    } finally {
      setSavingEdit(false);
    }
  };

  const handleToggleActive = async (item: AdminServiceablePincode) => {
    try {
      const updated = await serviceabilityApi.updateAdminPincode(item.id, {
        is_active: !item.is_active,
      });
      setPincodes((prev) => prev.map((p) => (p.id === updated.id ? updated : p)));
      toast.success(
        'PIN updated',
        `${updated.pincode} is now ${updated.is_active ? 'active' : 'inactive'}.`
      );
    } catch (err) {
      toast.error('Update failed', formatServiceabilityError(err, 'Please try again.'));
    }
  };

  const handleDelete = async (id: string) => {
    setDeletingId(id);
    try {
      await serviceabilityApi.deleteAdminPincode(id);
      setPincodes((prev) => prev.filter((p) => p.id !== id));
      setConfirmDeleteId(null);
      toast.success('PIN removed');
    } catch (err) {
      toast.error('Delete failed', formatServiceabilityError(err, 'Please try again.'));
    } finally {
      setDeletingId(null);
    }
  };

  if (demoMode) {
    return (
      <div className="bg-white rounded-card border border-line p-8 text-center space-y-2">
        <MapPin className="w-8 h-8 text-forest mx-auto" />
        <h2 className="font-heading text-xl text-ink">Delivery &amp; PIN Serviceability</h2>
        <p className="text-xs text-muted">
          Configurable PIN serviceability and delivery slots are managed in live API mode.
        </p>
      </div>
    );
  }

  return (
    <div className="space-y-6 pb-16">
      <header>
        <h1 className="font-heading text-2xl sm:text-3xl font-normal text-ink">
          Delivery &amp; PIN Serviceability
        </h1>
        <p className="font-sans text-sm text-muted mt-2">
          Configure serviceable 6-digit PIN codes, minimum order amounts, and delivery fees.
        </p>
      </header>

      {/* Add PIN Form */}
      <form
        onSubmit={handleCreatePin}
        className="bg-white rounded-card border border-line p-5 space-y-4 text-xs"
      >
        <h3 className="font-heading text-base text-ink">Add Serviceable PIN Code</h3>
        {formError && (
          <p role="alert" className="text-xs text-red bg-red/10 border border-red/20 rounded-[8px] px-3 py-2">
            {formError}
          </p>
        )}
        <div className="grid grid-cols-1 sm:grid-cols-6 gap-3">
          <input
            type="text"
            aria-label="PIN code"
            value={newPin}
            onChange={(e) => setNewPin(e.target.value)}
            placeholder="6-digit PIN (e.g. 560038)"
            className="px-3 py-1.5 rounded-[8px] border border-line text-ink"
          />
          <input
            type="text"
            aria-label="City"
            value={newCity}
            onChange={(e) => setNewCity(e.target.value)}
            placeholder="City"
            className="px-3 py-1.5 rounded-[8px] border border-line text-ink"
          />
          <input
            type="text"
            aria-label="State"
            value={newState}
            onChange={(e) => setNewState(e.target.value)}
            placeholder="State"
            className="px-3 py-1.5 rounded-[8px] border border-line text-ink"
          />
          <input
            type="number"
            min="0"
            aria-label="Min order (INR)"
            value={newMinOrderRupees}
            onChange={(e) => setNewMinOrderRupees(e.target.value)}
            placeholder="Min order (INR)"
            className="px-3 py-1.5 rounded-[8px] border border-line text-ink"
          />
          <input
            type="number"
            min="0"
            aria-label="Delivery fee (INR)"
            value={newFeeRupees}
            onChange={(e) => setNewFeeRupees(e.target.value)}
            placeholder="Fee (INR)"
            className="px-3 py-1.5 rounded-[8px] border border-line text-ink"
          />
          <input
            type="text"
            aria-label="Notes (optional)"
            value={newNotes}
            onChange={(e) => setNewNotes(e.target.value)}
            placeholder="Notes (optional)"
            className="px-3 py-1.5 rounded-[8px] border border-line text-ink"
          />
        </div>
        <div className="flex flex-wrap items-center justify-between gap-3">
          <label className="inline-flex items-center gap-2 font-sans text-sm text-ink cursor-pointer">
            <input
              type="checkbox"
              checked={newActive}
              onChange={(e) => setNewActive(e.target.checked)}
              className="w-4 h-4 accent-forest rounded"
            />
            Active immediately
          </label>
          <Button type="submit" variant="primary" size="sm" isLoading={creating}>
            Add PIN Code
          </Button>
        </div>
      </form>

      {/* Filters */}
      <div className="bg-white rounded-card border border-line p-4 flex flex-wrap items-center justify-between gap-3 text-xs">
        <input
          type="text"
          aria-label="Search PIN codes"
          value={searchQuery}
          onChange={(e) => {
            setOffset(0);
            setSearchQuery(e.target.value);
          }}
          placeholder="Search PIN, city, or state..."
          className="px-3 py-1.5 rounded-[8px] border border-line text-ink max-w-xs w-full"
        />
        <select
          aria-label="Filter PIN status"
          value={activeFilter}
          onChange={(e) => {
            setOffset(0);
            setActiveFilter(e.target.value as 'all' | 'active' | 'inactive');
          }}
          className="px-3 py-1.5 rounded-[8px] border border-line text-ink bg-white"
        >
          <option value="all">All PINs</option>
          <option value="active">Active only</option>
          <option value="inactive">Inactive only</option>
        </select>
      </div>

      {/* List */}
      {loading ? (
        <Skeleton className="h-48 w-full rounded-card" />
      ) : error ? (
        <div className="space-y-3">
          <ErrorState message={error} onRetry={() => setRetryTick((t) => t + 1)} />
          {isAuthError && (
            <div className="text-center">
              <Link to="/admin/login" className="text-xs font-semibold text-forest underline">
                Sign in to Admin Portal
              </Link>
            </div>
          )}
        </div>
      ) : pincodes.length === 0 ? (
        <div className="bg-white rounded-card border border-line p-8 text-center text-xs text-muted">
          No serviceable PIN codes configured yet.
        </div>
      ) : (
        <div className="space-y-3">
          <div className="bg-white rounded-card border border-line divide-y divide-line">
            {pincodes.map((item) => (
              <div key={item.id} className="p-4 space-y-3 text-xs">
                {editingId === item.id ? (
                  <form onSubmit={(e) => handleSaveEdit(e, item)} className="space-y-3">
                    <div className="flex items-center justify-between">
                      <span className="font-mono font-semibold text-sm text-ink">
                        Editing {item.pincode}
                      </span>
                    </div>
                    {editError && (
                      <p
                        role="alert"
                        className="text-xs text-red bg-red/10 border border-red/20 rounded-[8px] px-3 py-2"
                      >
                        {editError}
                      </p>
                    )}
                    <div className="grid grid-cols-1 sm:grid-cols-5 gap-2">
                      <input
                        type="text"
                        aria-label={`Edit city for ${item.pincode}`}
                        value={editCity}
                        onChange={(e) => setEditCity(e.target.value)}
                        placeholder="City"
                        className="px-3 py-1.5 rounded-[8px] border border-line text-ink"
                      />
                      <input
                        type="text"
                        aria-label={`Edit state for ${item.pincode}`}
                        value={editState}
                        onChange={(e) => setEditState(e.target.value)}
                        placeholder="State"
                        className="px-3 py-1.5 rounded-[8px] border border-line text-ink"
                      />
                      <input
                        type="number"
                        min="0"
                        aria-label={`Edit min order for ${item.pincode}`}
                        value={editMinOrderRupees}
                        onChange={(e) => setEditMinOrderRupees(e.target.value)}
                        className="px-3 py-1.5 rounded-[8px] border border-line text-ink"
                      />
                      <input
                        type="number"
                        min="0"
                        aria-label={`Edit delivery fee for ${item.pincode}`}
                        value={editFeeRupees}
                        onChange={(e) => setEditFeeRupees(e.target.value)}
                        className="px-3 py-1.5 rounded-[8px] border border-line text-ink"
                      />
                      <input
                        type="text"
                        aria-label={`Edit notes for ${item.pincode}`}
                        value={editNotes}
                        onChange={(e) => setEditNotes(e.target.value)}
                        placeholder="Notes"
                        className="px-3 py-1.5 rounded-[8px] border border-line text-ink"
                      />
                    </div>
                    <div className="flex items-center gap-2">
                      <Button type="submit" variant="primary" size="sm" isLoading={savingEdit}>
                        Save Changes
                      </Button>
                      <Button
                        type="button"
                        variant="outline"
                        size="sm"
                        onClick={() => setEditingId(null)}
                      >
                        Cancel
                      </Button>
                    </div>
                  </form>
                ) : (
                  <div className="flex flex-wrap items-center justify-between gap-4">
                    <div>
                      <p className="font-mono font-semibold text-sm text-ink">
                        {item.pincode}{' '}
                        <span className="font-sans font-normal text-muted">
                          — {item.city}, {item.state}
                        </span>
                      </p>
                      <p className="text-muted mt-0.5">
                        Min order: {formatCurrency(item.min_order_minor / 100)} • Delivery fee:{' '}
                        {formatCurrency(item.delivery_fee_minor / 100)} •{' '}
                        <span className={item.is_active ? 'text-forest font-medium' : 'text-red'}>
                          {item.is_active ? 'Active' : 'Inactive'}
                        </span>
                      </p>
                      {item.notes && <p className="text-muted mt-0.5">{item.notes}</p>}
                    </div>
                    <div className="flex flex-wrap items-center gap-2">
                      <Button
                        type="button"
                        variant="outline"
                        size="sm"
                        aria-label={`Edit ${item.pincode}`}
                        onClick={() => startEditing(item)}
                        icon={<Pencil className="w-3.5 h-3.5" />}
                      >
                        Edit
                      </Button>
                      <Button
                        type="button"
                        variant="outline"
                        size="sm"
                        onClick={() => handleToggleActive(item)}
                      >
                        {item.is_active ? 'Deactivate' : 'Activate'}
                      </Button>
                      {confirmDeleteId === item.id ? (
                        <>
                          <Button
                            type="button"
                            variant="primary"
                            size="sm"
                            isLoading={deletingId === item.id}
                            aria-label={`Confirm delete ${item.pincode}`}
                            onClick={() => handleDelete(item.id)}
                          >
                            Confirm Delete
                          </Button>
                          <Button
                            type="button"
                            variant="outline"
                            size="sm"
                            onClick={() => setConfirmDeleteId(null)}
                          >
                            Cancel
                          </Button>
                        </>
                      ) : (
                        <Button
                          type="button"
                          variant="ghost"
                          size="sm"
                          aria-label={`Delete ${item.pincode}`}
                          onClick={() => setConfirmDeleteId(item.id)}
                          icon={<Trash2 className="w-3.5 h-3.5 text-red" />}
                        >
                          Delete
                        </Button>
                      )}
                    </div>
                  </div>
                )}
              </div>
            ))}
          </div>

          {(offset > 0 || hasNextPage) && (
            <div className="flex items-center justify-between text-xs">
              <Button
                type="button"
                variant="outline"
                size="sm"
                disabled={offset === 0}
                onClick={() => setOffset((prev) => Math.max(0, prev - PAGE_SIZE))}
              >
                Previous
              </Button>
              <Button
                type="button"
                variant="outline"
                size="sm"
                disabled={!hasNextPage}
                onClick={() => setOffset((prev) => prev + PAGE_SIZE)}
              >
                Next
              </Button>
            </div>
          )}
        </div>
      )}
    </div>
  );
};

const DeliverySlotsSection: React.FC = () => {
  const demoMode = isDemoMode();
  const toast = useToast();

  const [slots, setSlots] = useState<AdminDeliverySlot[]>([]);
  const [loading, setLoading] = useState(!demoMode);
  const [error, setError] = useState<string | null>(null);
  const [dateFilter, setDateFilter] = useState('');
  const [activeFilter, setActiveFilter] = useState<'all' | 'active' | 'inactive'>('all');
  const [retryTick, setRetryTick] = useState(0);

  const [slotDate, setSlotDate] = useState('');
  const [label, setLabel] = useState('');
  const [startTime, setStartTime] = useState('06:00');
  const [endTime, setEndTime] = useState('09:00');
  const [cutoffTime, setCutoffTime] = useState('05:30');
  const [capacity, setCapacity] = useState('20');
  const [slotNotes, setSlotNotes] = useState('');
  const [editingSlotId, setEditingSlotId] = useState<string | null>(null);
  const [editSlotNotes, setEditSlotNotes] = useState('');
  const [creating, setCreating] = useState(false);
  const [formError, setFormError] = useState<string | null>(null);

  useEffect(() => {
    if (demoMode) return;
    let cancelled = false;
    async function load() {
      setLoading(true);
      setError(null);
      try {
        const res = await deliveryApi.listAdminSlots({
          slot_date: dateFilter || undefined,
          is_active:
            activeFilter === 'all' ? undefined : activeFilter === 'active',
          limit: 50,
        });
        if (!cancelled) setSlots(res.items);
      } catch (err) {
        if (!cancelled) {
          setError(err instanceof Error ? err.message : 'Failed to load delivery slots');
        }
      } finally {
        if (!cancelled) setLoading(false);
      }
    }
    load();
    return () => {
      cancelled = true;
    };
  }, [demoMode, dateFilter, activeFilter, retryTick]);

  const handleCreateSlot = async (e: React.FormEvent) => {
    e.preventDefault();
    setFormError(null);
    setCreating(true);
    try {
      const created = await deliveryApi.createAdminSlot({
        slot_date: slotDate,
        label: label.trim(),
        start_time: startTime,
        end_time: endTime,
        cutoff_time: cutoffTime,
        capacity: Math.max(0, Number(capacity) || 0),
        is_active: true,
        ...(slotNotes.trim() ? { notes: slotNotes.trim() } : {}),
      });
      setSlots((prev) => [created, ...prev]);
      setLabel('');
      setSlotNotes('');
      toast.success('Delivery slot created', created.label);
    } catch (err) {
      const msg = err instanceof Error ? err.message : 'Unable to create delivery slot';
      setFormError(msg);
      toast.error('Create slot failed', msg);
    } finally {
      setCreating(false);
    }
  };

  const handleToggleSlot = async (slot: AdminDeliverySlot) => {
    try {
      const updated = await deliveryApi.updateAdminSlot(slot.id, {
        is_active: !slot.is_active,
      });
      setSlots((prev) => prev.map((s) => (s.id === updated.id ? updated : s)));
      toast.success('Slot updated', `${updated.label} is now ${updated.is_active ? 'active' : 'inactive'}.`);
    } catch (err) {
      toast.error('Update failed', err instanceof Error ? err.message : 'Please try again.');
    }
  };

  const handleSaveSlotNotes = async (slot: AdminDeliverySlot) => {
    try {
      const updated = await deliveryApi.updateAdminSlot(slot.id, {
        notes: editSlotNotes.trim() || null,
      });
      setSlots((prev) => prev.map((s) => (s.id === updated.id ? updated : s)));
      setEditingSlotId(null);
      toast.success('Slot notes updated', updated.label);
    } catch (err) {
      toast.error('Update failed', err instanceof Error ? err.message : 'Please try again.');
    }
  };

  const handleDeleteSlot = async (id: string) => {
    try {
      await deliveryApi.deleteAdminSlot(id);
      setSlots((prev) => prev.filter((s) => s.id !== id));
      toast.success('Slot deleted');
    } catch (err) {
      toast.error('Delete failed', err instanceof Error ? err.message : 'Please try again.');
    }
  };

  if (demoMode) {
    return (
      <div className="bg-white rounded-card border border-line p-8 text-center space-y-2">
        <Clock className="w-8 h-8 text-forest mx-auto" />
        <h2 className="font-heading text-xl text-ink">Delivery Slots &amp; Capacity</h2>
        <p className="text-xs text-muted">
          Configurable delivery slots and capacities are managed in live API mode.
        </p>
      </div>
    );
  }

  return (
    <div className="space-y-6 pb-20">
      <div>
        <h2 className="font-heading text-2xl font-normal text-ink">
          Delivery Slots &amp; Capacity
        </h2>
        <p className="text-xs text-muted mt-0.5">
          Configure Asia/Kolkata delivery windows, order cutoffs, and slot capacities.
        </p>
      </div>

      {/* Create Slot Form */}
      <form
        onSubmit={handleCreateSlot}
        className="bg-white rounded-card border border-line p-5 space-y-4 text-xs"
      >
        <h3 className="font-heading text-base text-ink">Create Delivery Slot</h3>
        {formError && (
          <p role="alert" className="text-xs text-red bg-red/10 border border-red/20 rounded-[8px] px-3 py-2">
            {formError}
          </p>
        )}
        <div className="grid grid-cols-1 sm:grid-cols-3 lg:grid-cols-6 gap-3">
          <input
            type="date"
            aria-label="Slot date"
            value={slotDate}
            onChange={(e) => setSlotDate(e.target.value)}
            className="px-3 py-1.5 rounded-[8px] border border-line text-ink"
          />
          <input
            type="text"
            aria-label="Slot label"
            value={label}
            onChange={(e) => setLabel(e.target.value)}
            placeholder="Morning (6 AM - 9 AM)"
            className="px-3 py-1.5 rounded-[8px] border border-line text-ink"
          />
          <input
            type="time"
            aria-label="Start time"
            value={startTime}
            onChange={(e) => setStartTime(e.target.value)}
            className="px-3 py-1.5 rounded-[8px] border border-line text-ink"
          />
          <input
            type="time"
            aria-label="End time"
            value={endTime}
            onChange={(e) => setEndTime(e.target.value)}
            className="px-3 py-1.5 rounded-[8px] border border-line text-ink"
          />
          <input
            type="time"
            aria-label="Cutoff time"
            value={cutoffTime}
            onChange={(e) => setCutoffTime(e.target.value)}
            className="px-3 py-1.5 rounded-[8px] border border-line text-ink"
          />
          <input
            type="number"
            min="0"
            aria-label="Capacity"
            value={capacity}
            onChange={(e) => setCapacity(e.target.value)}
            placeholder="Capacity"
            className="px-3 py-1.5 rounded-[8px] border border-line text-ink"
          />
        </div>
        <input
          type="text"
          maxLength={500}
          aria-label="Slot notes (optional)"
          value={slotNotes}
          onChange={(e) => setSlotNotes(e.target.value)}
          placeholder="Notes (optional, max 500 chars)"
          className="w-full px-3 py-1.5 rounded-[8px] border border-line text-ink"
        />
        <Button type="submit" variant="primary" size="sm" isLoading={creating}>
          Create Slot
        </Button>
      </form>

      {/* Filters */}
      <div className="bg-white rounded-card border border-line p-4 flex flex-wrap items-center justify-between gap-3 text-xs">
        <input
          type="date"
          aria-label="Filter by slot date"
          value={dateFilter}
          onChange={(e) => setDateFilter(e.target.value)}
          className="px-3 py-1.5 rounded-[8px] border border-line text-ink"
        />
        <select
          aria-label="Filter slot status"
          value={activeFilter}
          onChange={(e) => setActiveFilter(e.target.value as 'all' | 'active' | 'inactive')}
          className="px-3 py-1.5 rounded-[8px] border border-line text-ink bg-white"
        >
          <option value="all">All slots</option>
          <option value="active">Active only</option>
          <option value="inactive">Inactive only</option>
        </select>
      </div>

      {/* Slots List */}
      {loading ? (
        <Skeleton className="h-48 w-full rounded-card" />
      ) : error ? (
        <ErrorState message={error} onRetry={() => setRetryTick((t) => t + 1)} />
      ) : slots.length === 0 ? (
        <div className="bg-white rounded-card border border-line p-8 text-center text-xs text-muted">
          No delivery slots configured yet.
        </div>
      ) : (
        <div className="bg-white rounded-card border border-line divide-y divide-line">
          {slots.map((slot) => (
            <div key={slot.id} className="p-4 flex flex-wrap items-center justify-between gap-4 text-xs">
              <div>
                <p className="font-semibold text-sm text-ink">
                  {slot.label}{' '}
                  <span className="font-mono text-xs text-muted">({slot.slot_date})</span>
                </p>
                <p className="text-muted mt-0.5">
                  {slot.start_time} – {slot.end_time} (Cutoff {slot.cutoff_time}) • Remaining:{' '}
                  {slot.remaining_capacity}/{slot.capacity} •{' '}
                  <span className={slot.is_active ? 'text-forest font-medium' : 'text-red'}>
                    {slot.is_active ? 'Active' : 'Inactive'}
                  </span>
                </p>
                {editingSlotId === slot.id ? (
                  <div className="flex flex-wrap items-center gap-2 mt-2">
                    <input
                      type="text"
                      maxLength={500}
                      aria-label={`Edit notes for ${slot.label}`}
                      value={editSlotNotes}
                      onChange={(e) => setEditSlotNotes(e.target.value)}
                      placeholder="Notes (optional)"
                      className="px-2.5 py-1 rounded-[8px] border border-line text-ink min-w-[220px]"
                    />
                    <Button
                      type="button"
                      variant="primary"
                      size="sm"
                      onClick={() => handleSaveSlotNotes(slot)}
                    >
                      Save
                    </Button>
                    <Button
                      type="button"
                      variant="ghost"
                      size="sm"
                      onClick={() => setEditingSlotId(null)}
                    >
                      Cancel
                    </Button>
                  </div>
                ) : (
                  slot.notes && <p className="text-muted mt-0.5">{slot.notes}</p>
                )}
              </div>
              <div className="flex items-center gap-2">
                {editingSlotId !== slot.id && (
                  <Button
                    type="button"
                    variant="outline"
                    size="sm"
                    aria-label={`Edit notes for ${slot.label}`}
                    onClick={() => {
                      setEditingSlotId(slot.id);
                      setEditSlotNotes(slot.notes ?? '');
                    }}
                  >
                    Edit Notes
                  </Button>
                )}
                <Button
                  type="button"
                  variant="outline"
                  size="sm"
                  onClick={() => handleToggleSlot(slot)}
                >
                  {slot.is_active ? 'Deactivate' : 'Activate'}
                </Button>
                <Button
                  type="button"
                  variant="ghost"
                  size="sm"
                  aria-label={`Delete ${slot.label}`}
                  onClick={() => handleDeleteSlot(slot.id)}
                  icon={<Trash2 className="w-3.5 h-3.5 text-red" />}
                >
                  Delete
                </Button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};

export const AdminDeliveryPage: React.FC = () => (
  <div className='space-y-10'>
    <PinServiceabilitySection />
    <hr className='border-line' />
    <DeliverySlotsSection />
  </div>
);
