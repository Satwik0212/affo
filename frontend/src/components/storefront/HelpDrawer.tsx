import React, { useState } from 'react';
import { Drawer } from '../ui/Drawer';
import { Button } from '../ui/Button';
import { HelpCircle, Phone, Mail, Clock, MessageSquare } from 'lucide-react';
import { businessInfo } from '../../config/business';
import { formatMailtoHref, formatTelHref, formatWhatsAppHref } from '../../lib/contact';
import { isDemoMode } from '../../lib/api/config';
import { engagementApi } from '../../lib/api/engagement';
import { useToast } from '../ui/Toast';

export const HelpDrawer: React.FC = () => {
  const [isOpen, setIsOpen] = useState(false);
  const [contactName, setContactName] = useState('');
  const [contactInfo, setContactInfo] = useState('');
  const [contactMessage, setContactMessage] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const toast = useToast();

  const handleSubmitContact = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!contactName.trim() || !contactInfo.trim() || !contactMessage.trim()) return;
    if (isDemoMode()) {
      toast.info('Support Assistant', 'Demo mode: helpline active between 6:00 AM and 8:00 PM.');
      setContactMessage('');
      return;
    }
    setSubmitting(true);
    try {
      await engagementApi.submitContactRequest({
        name: contactName.trim(),
        contact: contactInfo.trim(),
        message: contactMessage.trim(),
      });
      toast.success('Request submitted', 'Our support team will reach out shortly.');
      setContactMessage('');
    } catch (err) {
      toast.error('Submission failed', err instanceof Error ? err.message : 'Please try again.');
    } finally {
      setSubmitting(false);
    }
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
          <div className="bg-cream rounded-[10px] p-4 border border-line space-y-3">
            <h4 className="font-heading font-medium text-sm text-forest-deep">Customer Care Line</h4>
            <div className="space-y-2">
              <a
                href={formatTelHref(businessInfo.supportPhone) ?? undefined}
                className="flex items-center gap-2.5 p-2.5 rounded-[8px] bg-white border border-line hover:border-forest text-ink font-medium transition-colors"
              >
                <Phone className="w-4 h-4 stroke-[1.5] text-forest" />
                <span>{businessInfo.supportPhone}</span>
              </a>
              <a
                href={formatMailtoHref(businessInfo.supportEmail) ?? undefined}
                className="flex items-center gap-2.5 p-2.5 rounded-[8px] bg-white border border-line hover:border-forest text-ink font-medium transition-colors"
              >
                <Mail className="w-4 h-4 stroke-[1.5] text-forest" />
                <span>{businessInfo.supportEmail}</span>
              </a>
              {formatWhatsAppHref(
                businessInfo.whatsappNumber,
                'Hi Annapurna team, I need help with an order.'
              ) && (
                <a
                  href={
                    formatWhatsAppHref(
                      businessInfo.whatsappNumber,
                      'Hi Annapurna team, I need help with an order.'
                    ) ?? undefined
                  }
                  target="_blank"
                  rel="noopener noreferrer"
                  className="flex items-center gap-2.5 p-2.5 rounded-[8px] bg-white border border-line hover:border-forest text-forest font-medium transition-colors"
                >
                  <MessageSquare className="w-4 h-4 stroke-[1.5] text-forest" />
                  <span>Chat on WhatsApp</span>
                </a>
              )}
            </div>
            <div className="flex items-center gap-2 text-muted text-[11px] pt-1">
              <Clock className="w-3.5 h-3.5 text-forest shrink-0" />
              <span>{businessInfo.operatingHours}</span>
            </div>
          </div>

          {/* Frequently Asked Questions */}
          <div className="space-y-3">
            <h4 className="font-heading font-medium text-sm text-ink">Frequently Asked Questions</h4>
            <div className="space-y-2">
              <div className="p-3 bg-white rounded-[10px] border border-line">
                <p className="font-semibold text-ink">When is my order delivered?</p>
                <p className="text-muted mt-1 leading-relaxed">
                  Morning delivery slots run from 6:00 AM to 9:00 AM across Delhi NCR.
                </p>
              </div>

              <div className="p-3 bg-white rounded-[10px] border border-line">
                <p className="font-semibold text-ink">Can I return items if unsatisfied?</p>
                <p className="text-muted mt-1 leading-relaxed">
                  Yes, reach out via the helpline or your order history within 24 hours of delivery.
                </p>
              </div>
            </div>
          </div>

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
              isLoading={submitting}
              icon={<MessageSquare className="w-4 h-4" />}
            >
              Send Message
            </Button>
          </form>
        </div>
      </Drawer>
    </>
  );
};
