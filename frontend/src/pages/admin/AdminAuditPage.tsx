import React, { useEffect, useState } from 'react';
import {
  adminApi,
  type AdminAuditEventItem,
  type AdminNotificationChannel,
  type AdminNotificationItem,
} from '../../lib/api/admin';
import { isDemoMode } from '../../lib/api/config';
import { Button } from '../../components/ui/Button';
import { Drawer } from '../../components/ui/Drawer';
import { ErrorState } from '../../components/ui/ErrorState';
import { Skeleton } from '../../components/ui/Skeleton';
import { useToast } from '../../components/ui/Toast';
import {
  AdminPageHeader,
  AdminStatusPill,
  AdminSummaryStrip,
  ADMIN_FIELD_CLASS,
  ADMIN_SELECT_CLASS,
  PRIMARY_GREEN_BTN_CLASS,
} from '../../components/admin/AdminPageUI';
import { cn, formatDateTime } from '../../lib/utils';
import { Activity, Bell, ShieldCheck } from 'lucide-react';

export const AdminAuditPage: React.FC = () => {
  const demoMode = isDemoMode();
  const toast = useToast();

  // Audit Events state
  const [events, setEvents] = useState<AdminAuditEventItem[]>([]);
  const [eventsNextCursor, setEventsNextCursor] = useState<string | null>(null);
  const [eventsLoading, setEventsLoading] = useState(!demoMode);
  const [eventsLoadingMore, setEventsLoadingMore] = useState(false);
  const [eventsError, setEventsError] = useState<string | null>(null);

  const [actionFilter, setActionFilter] = useState('');
  const [entityTypeFilter, setEntityTypeFilter] = useState('');
  const [startDate, setStartDate] = useState('');
  const [endDate, setEndDate] = useState('');

  const [selectedEvent, setSelectedEvent] = useState<AdminAuditEventItem | null>(null);
  const [eventDetailLoading, setEventDetailLoading] = useState(false);

  // Notifications state
  const [notifications, setNotifications] = useState<AdminNotificationItem[]>([]);
  const [unreadCount, setUnreadCount] = useState(0);
  const [notifChannelFilter, setNotifChannelFilter] = useState<AdminNotificationChannel | 'all'>('all');
  const [notifLoading, setNotifLoading] = useState(!demoMode);

  const [newTitle, setNewTitle] = useState('');
  const [newBody, setNewBody] = useState('');
  const [newChannel, setNewChannel] = useState<AdminNotificationChannel>('in_app');
  const [sendingNotif, setSendingNotif] = useState(false);

  useEffect(() => {
    if (demoMode) return;
    let cancelled = false;
    async function loadEvents() {
      setEventsLoading(true);
      setEventsError(null);
      try {
        const res = await adminApi.getAuditEvents({
          action: actionFilter || undefined,
          entity_type: entityTypeFilter || undefined,
          start_date: startDate || undefined,
          end_date: endDate || undefined,
          limit: 20,
        });
        if (!cancelled) {
          setEvents(res.items);
          setEventsNextCursor(res.next_cursor ?? null);
        }
      } catch (err) {
        if (!cancelled) {
          setEventsError(err instanceof Error ? err.message : 'Failed to load audit events');
        }
      } finally {
        if (!cancelled) setEventsLoading(false);
      }
    }
    loadEvents();
    return () => {
      cancelled = true;
    };
  }, [demoMode, actionFilter, entityTypeFilter, startDate, endDate]);

  useEffect(() => {
    if (demoMode) return;
    let cancelled = false;
    async function loadNotifications() {
      setNotifLoading(true);
      try {
        const res = await adminApi.getNotifications({
          channel: notifChannelFilter,
          limit: 20,
        });
        if (!cancelled) {
          setNotifications(res.items);
          setUnreadCount(res.unread_count);
        }
      } catch {
        // Handled cleanly in UI
      } finally {
        if (!cancelled) setNotifLoading(false);
      }
    }
    loadNotifications();
    return () => {
      cancelled = true;
    };
  }, [demoMode, notifChannelFilter]);

  const handleLoadMoreEvents = async () => {
    if (!eventsNextCursor || eventsLoadingMore) return;
    setEventsLoadingMore(true);
    try {
      const res = await adminApi.getAuditEvents({
        action: actionFilter || undefined,
        entity_type: entityTypeFilter || undefined,
        start_date: startDate || undefined,
        end_date: endDate || undefined,
        cursor: eventsNextCursor,
        limit: 20,
      });
      setEvents((prev) => [...prev, ...res.items]);
      setEventsNextCursor(res.next_cursor ?? null);
    } catch (err) {
      toast.error('Failed to load more events', err instanceof Error ? err.message : 'Please try again.');
    } finally {
      setEventsLoadingMore(false);
    }
  };

  const handleOpenEventDetail = async (id: string) => {
    setEventDetailLoading(true);
    try {
      const detail = await adminApi.getAuditEvent(id);
      setSelectedEvent(detail);
    } catch (err) {
      toast.error('Failed to load event detail', err instanceof Error ? err.message : 'Please try again.');
    } finally {
      setEventDetailLoading(false);
    }
  };

  const handleMarkRead = async (id: string) => {
    try {
      const updated = await adminApi.markNotificationRead(id);
      setNotifications((prev) =>
        prev.map((n) => (n.id === id ? updated : n))
      );
      setUnreadCount((c) => Math.max(0, c - 1));
    } catch (err) {
      toast.error('Mark read failed', err instanceof Error ? err.message : 'Please try again.');
    }
  };

  const handleMarkAllRead = async () => {
    try {
      const res = await adminApi.markAllNotificationsRead();
      setNotifications((prev) => prev.map((n) => ({ ...n, is_read: true })));
      setUnreadCount(res.unread_count);
    } catch (err) {
      toast.error('Bulk read failed', err instanceof Error ? err.message : 'Please try again.');
    }
  };

  const handleCreateNotification = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newTitle.trim() || !newBody.trim()) return;
    setSendingNotif(true);
    try {
      const created = await adminApi.createNotification({
        channel: newChannel,
        title: newTitle.trim(),
        body: newBody.trim(),
      });
      setNotifications((prev) => [created, ...prev]);
      setUnreadCount((c) => c + 1);
      setNewTitle('');
      setNewBody('');
      toast.success('Notification sent', created.title);
    } catch (err) {
      toast.error('Failed to send notification', err instanceof Error ? err.message : 'Please try again.');
    } finally {
      setSendingNotif(false);
    }
  };

  if (demoMode) {
    return (
      <div className="bg-white rounded-card border border-line p-8 text-center space-y-2">
        <ShieldCheck className="w-8 h-8 text-forest mx-auto" />
        <h2 className="font-heading text-xl text-ink">Audit Log &amp; Internal Notifications</h2>
        <p className="text-xs text-muted">
          Audit trails and internal admin notifications are active in live API mode.
        </p>
      </div>
    );
  }

  return (
    <div className="space-y-6 pb-16">
      <AdminPageHeader
        title="Audit Log & Internal Alerts"
        subtitle="Inspect sanitized operational audit events and manage internal admin notifications."
      />

      <AdminSummaryStrip
        ariaLabel="Audit and notifications summary"
        items={[
          {
            label: 'Loaded audit events',
            value: events.length,
            hint: 'Click any row for payload detail',
            icon: ShieldCheck,
            tone: 'green',
          },
          {
            label: 'Unread alerts',
            value: unreadCount,
            hint: 'Internal admin notifications',
            icon: Bell,
            tone: unreadCount > 0 ? 'amber' : 'neutral',
          },
          {
            label: 'Loaded alerts',
            value: notifications.length,
            hint: 'In selected channel filter',
            icon: Activity,
            tone: 'blue',
          },
        ]}
        loading={eventsLoading && notifLoading}
      />

      {/* Notifications Panel */}
      <div className="bg-white rounded-card border border-line p-6 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div className="flex items-center gap-2">
            <Bell aria-hidden="true" className="w-4 h-4 text-forest" />
            <h2 className="font-heading text-lg font-normal text-ink">
              Internal Notifications ({unreadCount} unread)
            </h2>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <select
              aria-label="Filter notifications by channel"
              value={notifChannelFilter}
              onChange={(e) =>
                setNotifChannelFilter(e.target.value as AdminNotificationChannel | 'all')
              }
              className={cn(ADMIN_SELECT_CLASS, 'h-9 text-xs')}
            >
              <option value="all">All channels</option>
              <option value="in_app">In-App</option>
              <option value="email">Email</option>
              <option value="sms">SMS</option>
              <option value="whatsapp">WhatsApp</option>
            </select>
            <Button
              variant="outline"
              size="sm"
              type="button"
              disabled={unreadCount === 0}
              onClick={handleMarkAllRead}
              className="font-sans"
            >
              Mark all read
            </Button>
          </div>
        </div>

        {notifLoading ? (
          <div role="status" aria-busy="true" aria-label="Loading notifications" className="space-y-2">
            <Skeleton className="h-14 w-full rounded-[10px]" />
            <Skeleton className="h-14 w-full rounded-[10px]" />
          </div>
        ) : notifications.length === 0 ? (
          <p className="font-sans text-sm text-muted py-4 text-center">No notifications found.</p>
        ) : (
          <div className="divide-y divide-line border border-line rounded-[10px] overflow-hidden">
            {notifications.map((n) => (
              <div key={n.id} className="p-4 flex items-start justify-between gap-4 font-sans text-xs bg-white hover:bg-cream/60 transition-colors">
                <div className="min-w-0 space-y-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="font-semibold text-sm text-ink">{n.title}</span>
                    <AdminStatusPill label={n.channel.toUpperCase()} tone="neutral" />
                    {!n.is_read && (
                      <AdminStatusPill label="Unread" tone="green" />
                    )}
                  </div>
                  <p className="text-muted text-sm">{n.body}</p>
                </div>
                {!n.is_read && (
                  <Button
                    variant="outline"
                    size="sm"
                    type="button"
                    onClick={() => handleMarkRead(n.id)}
                    className="font-sans shrink-0"
                  >
                    Mark read
                  </Button>
                )}
              </div>
            ))}
          </div>
        )}

        <form onSubmit={handleCreateNotification} className="pt-4 border-t border-line grid grid-cols-1 sm:grid-cols-4 gap-2">
          <input
            type="text"
            aria-label="Notification title"
            value={newTitle}
            onChange={(e) => setNewTitle(e.target.value)}
            placeholder="Notification title..."
            className={cn(ADMIN_FIELD_CLASS, 'h-9 py-0 text-xs')}
          />
          <input
            type="text"
            aria-label="Notification body"
            value={newBody}
            onChange={(e) => setNewBody(e.target.value)}
            placeholder="Message body..."
            className={cn(ADMIN_FIELD_CLASS, 'h-9 py-0 text-xs sm:col-span-2')}
          />
          <div className="flex items-center gap-2">
            <select
              aria-label="Notification channel"
              value={newChannel}
              onChange={(e) => setNewChannel(e.target.value as AdminNotificationChannel)}
              className={cn(ADMIN_SELECT_CLASS, 'h-9 text-xs flex-1')}
            >
              <option value="in_app">in_app</option>
              <option value="email">email</option>
              <option value="sms">sms</option>
              <option value="whatsapp">whatsapp</option>
            </select>
            <button
              type="submit"
              disabled={sendingNotif}
              className={PRIMARY_GREEN_BTN_CLASS}
            >
              {sendingNotif ? 'Sending…' : 'Send'}
            </button>
          </div>
        </form>
      </div>

      {/* Audit Events Panel */}
      <div className="bg-white rounded-card border border-line p-6 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <h2 className="font-heading text-lg font-normal text-ink">Audit Events</h2>
          <div className="flex flex-wrap items-center gap-2">
            <input
              type="text"
              aria-label="Filter by action"
              value={actionFilter}
              onChange={(e) => setActionFilter(e.target.value)}
              placeholder="Filter action..."
              className={cn(ADMIN_FIELD_CLASS, 'h-9 py-0 text-xs w-auto')}
            />
            <input
              type="text"
              aria-label="Filter by entity type"
              value={entityTypeFilter}
              onChange={(e) => setEntityTypeFilter(e.target.value)}
              placeholder="Entity type..."
              className={cn(ADMIN_FIELD_CLASS, 'h-9 py-0 text-xs w-auto')}
            />
            <input
              type="date"
              aria-label="Audit start date"
              value={startDate}
              onChange={(e) => setStartDate(e.target.value)}
              className={cn(ADMIN_FIELD_CLASS, 'h-9 py-0 text-xs w-auto')}
            />
            <input
              type="date"
              aria-label="Audit end date"
              value={endDate}
              onChange={(e) => setEndDate(e.target.value)}
              className={cn(ADMIN_FIELD_CLASS, 'h-9 py-0 text-xs w-auto')}
            />
          </div>
        </div>

        {eventsLoading ? (
          <div role="status" aria-busy="true" aria-label="Loading audit events" className="space-y-2">
            <Skeleton className="h-14 w-full rounded-[10px]" />
            <Skeleton className="h-14 w-full rounded-[10px]" />
            <Skeleton className="h-14 w-full rounded-[10px]" />
          </div>
        ) : eventsError ? (
          <ErrorState message={eventsError} />
        ) : events.length === 0 ? (
          <p className="font-sans text-sm text-muted py-6 text-center">No matching audit events.</p>
        ) : (
          <>
            <div className="divide-y divide-line border border-line rounded-[10px] overflow-hidden">
              {events.map((ev) => (
                <button
                  key={ev.id}
                  type="button"
                  onClick={() => handleOpenEventDetail(ev.id)}
                  className="w-full text-left p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-2 text-xs bg-white hover:bg-cream/80 transition-colors focus:outline-none focus-visible:ring-2 focus-visible:ring-inset focus-visible:ring-forest"
                >
                  <div className="min-w-0">
                    <p className="font-mono font-semibold text-ink">{ev.action}</p>
                    <p className="font-sans text-muted mt-0.5">
                      {ev.entity_type}
                      {ev.entity_id ? ` • ${ev.entity_id}` : ''}
                    </p>
                  </div>
                  <span className="font-sans text-muted tabular-nums shrink-0">
                    {formatDateTime(ev.created_at)}
                  </span>
                </button>
              ))}
            </div>
            {eventsNextCursor && (
              <div className="flex justify-center sm:justify-start pt-2">
                <Button
                  variant="outline"
                  size="sm"
                  type="button"
                  onClick={handleLoadMoreEvents}
                  isLoading={eventsLoadingMore}
                  className="font-sans"
                >
                  Load more events
                </Button>
              </div>
            )}
          </>
        )}
      </div>

      <Drawer
        isOpen={Boolean(selectedEvent) || eventDetailLoading}
        onClose={() => setSelectedEvent(null)}
        title={selectedEvent ? selectedEvent.action : 'Audit Event Detail'}
        subtitle={selectedEvent ? `${selectedEvent.entity_type}` : undefined}
      >
        {eventDetailLoading ? (
          <Skeleton className="h-32 w-full rounded-lg" />
        ) : selectedEvent ? (
          <div className="space-y-3 text-xs">
            <p>
              <span className="text-muted">Event ID:</span>{' '}
              <span className="font-mono">{selectedEvent.id}</span>
            </p>
            {selectedEvent.actor_user_id && (
              <p>
                <span className="text-muted">Actor:</span>{' '}
                <span className="font-mono">{selectedEvent.actor_user_id}</span>
              </p>
            )}
            {selectedEvent.request_id && (
              <p>
                <span className="text-muted">Request ID:</span>{' '}
                <span className="font-mono">{selectedEvent.request_id}</span>
              </p>
            )}
            <div>
              <p className="text-muted mb-1">Sanitized Payload</p>
              <pre className="p-3 rounded-lg bg-cream border border-line text-[11px] overflow-x-auto">
                {JSON.stringify(selectedEvent.payload, null, 2)}
              </pre>
            </div>
          </div>
        ) : null}
      </Drawer>
    </div>
  );
};
