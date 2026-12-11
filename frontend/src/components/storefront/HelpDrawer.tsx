import React, { useState } from 'react';
import { Drawer } from '../ui/Drawer';
import { Button } from '../ui/Button';
import { HelpCircle, Phone, Mail, Clock, MessageSquare } from 'lucide-react';
import { getApprovedBusinessInfo, businessInfo } from '../../config/business';
import { isDemoMode } from '../../lib/api/config';
import { useToast } from '../ui/Toast';

export const HelpDrawer: React.FC = () => {
  const demoMode = isDemoMode();
  const approvedBusiness = demoMode ? businessInfo : getApprovedBusinessInfo();
  const [isOpen, setIsOpen] = useState(false);
  const [contactName, setContactName] = useState('');
  const [contactInfo, setContactInfo] = useState('');
  const [contactMessage, setContactMessage] = useState('');
  const toast = useToast();

  const handleSubmitContact = (e: React.FormEvent) => {
    e.preventDefault();
    if (!demoMode) return;
    if (!contactName.trim() || !contactInfo.trim() || !contactMessage.trim()) return;
    toast.info('Support Assistant', 'Demo mode: helpline active between 6:00 AM and 8:00 PM.');
    setContactMessage('');
  };

  return (
    <>
      {/* Discreet floating support trigger (Section 9: single clean button) */}
      <button
        onClick={() => setIsOpen(true)}
        className="fixed bottom-20 sm:bottom-6 right-6 z-30 w-11 h-11 rounded-[10px] bg-white border border-line text-forest shadow-soft flex items-center justify-center hover:bg-cream transition-colors"
        title="Customer Support"
        aria-label="Open support drawer"
      >
        <HelpCircle className="w-5 h-5 stroke-[1.5]" />
      </button>

      <Drawer
        isOpen={isOpen}
        onClose={() => setIsOpen(false)}
        title="Customer Support"
        subtitle="Assistance with produce, morning orders &amp; delivery"
      >
        <div className="space-y-6 text-xs text-ink">
          {/* Quick Contact Card */}
          {approvedBusiness ? (
            <div className="bg-cream rounded-[10px] p-4 border border-line space-y-3">
              <h4 className="font-heading font-medium text-sm text-forest-deep">Customer Care Line</h4>
              <div className="space-y-2">
                <a
                  href={`tel:${approvedBusiness.supportPhone}`}
                  className="flex items-center gap-2.5 p-2.5 rounded-[8px] bg-white border border-line hover:border-forest text-ink font-medium transition-colors"
                >
                  <Phone className="w-4 h-4 stroke-[1.5] text-forest" />
                  <span>{approvedBusiness.supportPhone}</span>
                </a>
                <a
                  href={`mailto:${approvedBusiness.supportEmail}`}
                  className="flex items-center gap-2.5 p-2.5 rounded-[8px] bg-white border border-line hover:border-forest text-ink font-medium transition-colors"
                >
                  <Mail className="w-4 h-4 stroke-[1.5] text-forest" />
                  <span>{approvedBusiness.supportEmail}</span>
                </a>
              </div>
              <div className="flex items-center gap-2 text-muted text-[11px] pt-1">
                <Clock className="w-3.5 h-3.5 text-forest shrink-0" />
                <span>{approvedBusiness.operatingHours}</span>
              </div>
            </div>
          ) : (
            <div className="bg-cream rounded-[10px] p-4 border border-line space-y-2">
              <h4 className="font-heading font-medium text-sm text-forest-deep">Order Support</h4>
              <p className="text-muted text-[11px] leading-relaxed">
                Track active orders and download receipts from your Order History. Direct helpline and support messaging will be enabled once contact channels are configured.
              </p>
            </div>
          )}

          {/* Frequently Asked Questions */}
          <div className="space-y-3">
            <h4 className="font-heading font-medium text-sm text-ink">Frequently Asked Questions</h4>
            <div className="space-y-2">
              <div className="p-3 bg-white rounded-[10px] border border-line">
                <p className="font-semibold text-ink">How do I check delivery availability?</p>
                <p className="text-muted mt-1 leading-relaxed">
                  {demoMode
                    ? 'Morning delivery slots run from 6:00 AM to 9:00 AM across Delhi NCR.'
                    : 'Enter your 6-digit PIN code in the header or during checkout to verify serviceability and available delivery slots.'}
                </p>
              </div>

              <div className="p-3 bg-white rounded-[10px] border border-line">
                <p className="font-semibold text-ink">Where can I view my order updates?</p>
                <p className="text-muted mt-1 leading-relaxed">
                  Visit your Orders &amp; Tracking page to check live order status, cancel eligible orders, or download your order receipt.
                </p>
              </div>
            </div>
          </div>

          {demoMode && (
            <form onSubmit={handleSubmitContact} className="space-y-2.5 pt-2 border-t border-line">
              <h4 className="font-heading font-medium text-sm text-forest-deep">Send a Support Message</h4>
              <input
                type="text"
                placeholder="Your name"
                value={contactName}
                onChange={(e) => setContactName(e.target.value)}
                className="w-full rounded-lg border border-line px-3 py-2 text-xs"
                required
              />
              <input
                type="text"
                placeholder="Phone or email"
                value={contactInfo}
                onChange={(e) => setContactInfo(e.target.value)}
                className="w-full rounded-lg border border-line px-3 py-2 text-xs"
                required
              />
              <textarea
                placeholder="How can we help?"
                value={contactMessage}
                onChange={(e) => setContactMessage(e.target.value)}
                rows={3}
                className="w-full rounded-lg border border-line px-3 py-2 text-xs"
                required
              />
              <Button
                type="submit"
                variant="primary"
                size="sm"
                fullWidth
                icon={<MessageSquare className="w-4 h-4" />}
              >
                Send Message
              </Button>
            </form>
          )}
        </div>
      </Drawer>
    </>
  );
};
