import { useQuery } from '@tanstack/react-query';
import { api } from '@/lib/api';

/** Shares the ['session'] query AuthGate already runs, so this adds no request. */
export function useSession() {
  const { data } = useQuery({ queryKey: ['session'], queryFn: api.getSession, retry: false });
  // Only an explicit false hides controls; the server still enforces admin on writes.
  return { session: data, isAdmin: data?.is_admin !== false };
}
