/** The backend sends naive ISO stamps that are UTC; add the zone so the browser does not read them as local. */
export const utc = (stamp: string) =>
  new Date(/(Z|[+-]\d\d(:?\d\d)?)$/i.test(stamp) || !/[T ]/.test(stamp) ? stamp : `${stamp}Z`);
