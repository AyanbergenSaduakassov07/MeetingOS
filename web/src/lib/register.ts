import { useQueries, useQuery } from '@tanstack/react-query';
import { api, type LedgerKind, type MeetingIntelligence, type MeetingSummary } from '@/lib/api';

const DAY_MS = 86_400_000;
const LEDGER_LIMIT = 1000;

export const LEDGER_KINDS = [
  'decision',
  'action_item',
  'poruchenie',
  'risk',
  'commitment',
  'concession',
  'condition',
  'assumption',
  'open_question',
] as const satisfies readonly LedgerKind[];

export interface OrgIntelligence {
  meetings: MeetingSummary[];
  intelligence: Array<{ meeting: MeetingSummary; data: MeetingIntelligence }>;
  failedCount: number;
  isLoading: boolean;
  isError: boolean;
  retry: () => void;
}

/** Meetings created within the last `periodDays` (all of them when null). */
export function meetingsInPeriod(
  meetings: MeetingSummary[],
  periodDays: number | null,
  now = Date.now(),
): MeetingSummary[] {
  if (periodDays === null) return meetings;
  const cutoff = now - periodDays * DAY_MS;
  return meetings.filter((m) => m.created_at !== null && Date.parse(m.created_at) >= cutoff);
}

/**
 * Extracted items across every meeting in the period, mirroring the window
 * the dashboard counts over (meeting created_at >= now - period_days).
 *
 * shortcut: N+1 intelligence fetches per page, add list endpoints when orgs exceed ~50 meetings
 */
export function useOrgIntelligence(periodDays: number | null, enabled = true): OrgIntelligence {
  const list = useQuery({ queryKey: ['meetings'], queryFn: api.listMeetings, enabled });
  const meetings = meetingsInPeriod(list.data ?? [], periodDays);

  const results = useQueries({
    queries: (enabled ? meetings : []).map((meeting) => ({
      queryKey: ['register-intelligence', meeting.id],
      queryFn: () => api.getIntelligence(meeting.id),
    })),
  });

  const intelligence = meetings.flatMap((meeting, i) => {
    const data = results[i]?.data;
    return data ? [{ meeting, data }] : [];
  });

  return {
    meetings,
    intelligence,
    failedCount: results.filter((r) => r.isError).length,
    isLoading: list.isLoading || results.some((r) => r.isLoading),
    isError: list.isError,
    retry: () => void list.refetch(),
  };
}

export function useLedgerRegister(
  kind: LedgerKind | 'all',
  statusFilter: string | null,
  periodDays: number | null,
  enabled: boolean,
) {
  const statuses = statusFilter?.split(',').filter(Boolean) ?? [];
  const filters = {
    kind: kind === 'all' ? undefined : [kind],
    status: statuses.length === 1 ? statuses[0] : undefined,
    limit: LEDGER_LIMIT,
  };
  const ledger = useQuery({
    queryKey: ['ledger', filters],
    queryFn: () => api.listLedger(filters),
    enabled,
  });
  const meetings = useQuery({
    queryKey: ['meetings'],
    queryFn: api.listMeetings,
    enabled: enabled && periodDays !== null,
  });
  const meetingIds = new Set(meetingsInPeriod(meetings.data ?? [], periodDays).map((m) => m.id));
  const records = (ledger.data?.items ?? []).filter(
    (record) =>
      (statuses.length <= 1 || statuses.includes(record.status)) &&
      (periodDays === null || (record.meeting_id !== null && meetingIds.has(record.meeting_id))),
  );

  return {
    records,
    failedCount: 0,
    isLoading: ledger.isLoading || (periodDays !== null && meetings.isLoading),
    isError: ledger.isError || (periodDays !== null && meetings.isError),
    retry: () => {
      if (ledger.isError) void ledger.refetch();
      if (periodDays !== null && meetings.isError) void meetings.refetch();
    },
  };
}
