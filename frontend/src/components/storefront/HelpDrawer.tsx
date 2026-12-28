import React, { useState } from 'react';
import { useTranslation } from 'react-i18next';
import '../../i18n';
import { Drawer } from '../ui/Drawer';
import { Button } from '../ui/Button';
import { HelpCircle, Phone, Mail, Clock, MessageSquare } from 'lucide-react';
import { getApprovedBusinessInfo, businessInfo } from '../../config/business';
import { isDemoMode } from '../../lib/api/config';
import { useToast } from '../ui/Toast';

export const HelpDrawer: React.FC = () => {
  const { t } = useTranslation();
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
    toast.info(t('shared.help.demoToastTitle'), t('shared.help.demoToastDesc'));
    setContactMessage('');
  };

  return (
    <>
      {/* Discreet floating support trigger */}
      <button
        onClick={() => setIsOpen(true)}
        className="fixed bottom-20 sm:bottom-6 right-6 z-30 w-11 h-11 rounded-[10px] bg-white border border-line text-forest shadow-soft flex items-center justify-center hover:bg-cream transition-colors"
        title={t('shared.help.triggerTitle')}
        aria-label={t('shared.help.triggerAria')}
      >
        <HelpCircle className="w-5 h-5 stroke-[1.5]" />
      </button>

      <Drawer
        isOpen={isOpen}
        onClose={() => setIsOpen(false)}
        title={t('shared.help.title')}
        subtitle={t('shared.help.subtitle')}
      >
        <div className="space-y-6 text-xs text-ink">
          {/* Quick Contact Card */}
          {approvedBusiness ? (
            <div className="bg-cream rounded-[10px] p-4 border border-line space-y-3">
              <h4 className="font-heading font-medium text-sm text-forest-deep">
                {t('shared.help.careLine')}
              </h4>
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
              <h4 className="font-heading font-medium text-sm text-forest-deep">
                {t('shared.help.orderSupport')}
              </h4>
              <p className="text-muted text-[11px] leading-relaxed">
                {t('shared.help.orderSupportDesc')}
              </p>
            </div>
          )}

          {/* Frequently Asked Questions */}
          <div className="space-y-3">
            <h4 className="font-heading font-medium text-sm text-ink">
              {t('shared.help.faqHeading')}
            </h4>
            <div className="space-y-2">
              <div className="p-3 bg-white rounded-[10px] border border-line">
                <p className="font-semibold text-ink">{t('shared.help.faq1Q')}</p>
                <p className="text-muted mt-1 leading-relaxed">
                  {demoMode ? t('shared.help.faq1DemoA') : t('shared.help.faq1ApiA')}
                </p>
              </div>

              <div className="p-3 bg-white rounded-[10px] border border-line">
                <p className="font-semibold text-ink">{t('shared.help.faq2Q')}</p>
                <p className="text-muted mt-1 leading-relaxed">
                  {t('shared.help.faq2A')}
                </p>
              </div>
            </div>
          </div>

          {demoMode && (
            <form onSubmit={handleSubmitContact} className="space-y-2.5 pt-2 border-t border-line">
              <h4 className="font-heading font-medium text-sm text-forest-deep">
                {t('shared.help.sendHeading')}
              </h4>
              <input
                type="text"
                placeholder={t('shared.help.namePlaceholder')}
                value={contactName}
                onChange={(e) => setContactName(e.target.value)}
                className="w-full rounded-lg border border-line px-3 py-2 text-xs"
                required
              />
              <input
                type="text"
                placeholder={t('shared.help.contactPlaceholder')}
                value={contactInfo}
                onChange={(e) => setContactInfo(e.target.value)}
                className="w-full rounded-lg border border-line px-3 py-2 text-xs"
                required
              />
              <textarea
                placeholder={t('shared.help.messagePlaceholder')}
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
                {t('shared.help.sendButton')}
              </Button>
            </form>
          )}
        </div>
      </Drawer>
    </>
  );
};
