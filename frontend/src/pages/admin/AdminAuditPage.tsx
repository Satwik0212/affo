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
import { formatDateTime } from '../../lib/utils';
import { Bell, ShieldCheck } from 'lucide-react';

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
    <div className="space-y-8 pb-20">
      <div>
        <h2 className="font-heading text-2xl font-normal text-ink">Audit Log &amp; Internal Alerts</h2>
        <p className="text-xs text-muted mt-0.5">
          Inspect sanitized operational audit events and manage internal admin notifications.
        </p>
      </div>

      {/* Notifications Panel */}
      <div className="bg-white rounded-card border border-line p-5 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-2">
            <Bell className="w-4 h-4 text-forest" />
            <h3 className="font-heading text-lg text-ink">
              Internal Notifications ({unreadCount} unread)
            </h3>
          </div>
          <div className="flex items-center gap-2">
            <select
              aria-label="Filter notifications by channel"
              value={notifChannelFilter}
              onChange={(e) =>
                setNotifChannelFilter(e.target.value as AdminNotificationChannel | 'all')
              }
              className="px-2.5 py-1.5 rounded-[8px] border border-line text-xs text-ink bg-white"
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
              disabled={unreadCount === 0}
              onClick={handleMarkAllRead}
            >
              Mark all read
            </Button>
          </div>
        </div>

        {notifLoading ? (
          <Skeleton className="h-24 w-full rounded-lg" />
        ) : notifications.length === 0 ? (
          <p className="text-xs text-muted">No notifications found.</p>
        ) : (
          <div className="divide-y divide-line">
            {notifications.map((n) => (
              <div key={n.id} className="py-3 flex items-start justify-between gap-3 text-xs">
                <div>
                  <div className="flex items-center gap-2">
                    <span className="font-semibold text-ink">{n.title}</span>
                    <span className="font-mono text-[10px] uppercase text-muted">{n.channel}</span>
                    {!n.is_read && (
                      <span className="text-[10px] px-1.5 py-0.5 rounded bg-forest text-white">
                        Unread
                      </span>
                    )}
                  </div>
                  <p className="text-muted mt-0.5">{n.body}</p>
                </div>
                {!n.is_read && (
                  <Button variant="ghost" size="sm" onClick={() => handleMarkRead(n.id)}>
                    Mark read
                  </Button>
                )}
              </div>
            ))}
          </div>
        )}

        <form onSubmit={handleCreateNotification} className="pt-3 border-t border-line grid grid-cols-1 sm:grid-cols-4 gap-2">
          <input
            type="text"
            aria-label="Notification title"
            value={newTitle}
            onChange={(e) => setNewTitle(e.target.value)}
            placeholder="Notification title..."
            className="px-2.5 py-1.5 rounded-[8px] border border-line text-xs text-ink"
          />
          <input
            type="text"
            aria-label="Notification body"
            value={newBody}
            onChange={(e) => setNewBody(e.target.value)}
            placeholder="Message body..."
            className="px-2.5 py-1.5 rounded-[8px] border border-line text-xs text-ink sm:col-span-2"
          />
          <div className="flex items-center gap-2">
            <select
              aria-label="Notification channel"
              value={newChannel}
              onChange={(e) => setNewChannel(e.target.value as AdminNotificationChannel)}
              className="px-2 py-1.5 rounded-[8px] border border-line text-xs text-ink bg-white"
            >
              <option value="in_app">in_app</option>
              <option value="email">email</option>
              <option value="sms">sms</option>
              <option value="whatsapp">whatsapp</option>
            </select>
            <Button type="submit" variant="primary" size="sm" isLoading={sendingNotif}>
              Send
            </Button>
          </div>
        </form>
      </div>

      {/* Audit Events Panel */}
      <div className="bg-white rounded-card border border-line p-5 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <h3 className="font-heading text-lg text-ink">Audit Events</h3>
          <div className="flex flex-wrap items-center gap-2">
            <input
              type="text"
              aria-label="Filter by action"
              value={actionFilter}
              onChange={(e) => setActionFilter(e.target.value)}
              placeholder="Filter action..."
              className="px-2.5 py-1.5 rounded-[8px] border border-line text-xs text-ink"
            />
            <input
              type="text"
              aria-label="Filter by entity type"
              value={entityTypeFilter}
              onChange={(e) => setEntityTypeFilter(e.target.value)}
              placeholder="Entity type..."
              className="px-2.5 py-1.5 rounded-[8px] border border-line text-xs text-ink"
            />
            <input
              type="date"
              aria-label="Audit start date"
              value={startDate}
              onChange={(e) => setStartDate(e.target.value)}
              className="px-2.5 py-1.5 rounded-[8px] border border-line text-xs text-ink"
            />
            <input
              type="date"
              aria-label="Audit end date"
              value={endDate}
              onChange={(e) => setEndDate(e.target.value)}
              className="px-2.5 py-1.5 rounded-[8px] border border-line text-xs text-ink"
            />
          </div>
        </div>

        {eventsLoading ? (
          <Skeleton className="h-48 w-full rounded-lg" />
        ) : eventsError ? (
          <ErrorState message={eventsError} />
        ) : events.length === 0 ? (
          <p className="text-xs text-muted">No matching audit events.</p>
        ) : (
          <>
            <div className="divide-y divide-line">
              {events.map((ev) => (
                <button
                  key={ev.id}
                  type="button"
                  onClick={() => handleOpenEventDetail(ev.id)}
                  className="w-full text-left py-3 flex items-center justify-between gap-4 text-xs hover:bg-cream/50 px-2 rounded"
                >
                  <div>
                    <p className="font-mono font-semibold text-ink">{ev.action}</p>
                    <p className="text-muted">
                      {ev.entity_type}
                      {ev.entity_id ? ` • ${ev.entity_id}` : ''}
                    </p>
                  </div>
                  <span className="text-muted">{formatDateTime(ev.created_at)}</span>
                </button>
              ))}
            </div>
            {eventsNextCursor && (
              <div className="flex justify-center pt-2">
                <Button
                  variant="outline"
                  size="sm"
                  onClick={handleLoadMoreEvents}
                  isLoading={eventsLoadingMore}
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
