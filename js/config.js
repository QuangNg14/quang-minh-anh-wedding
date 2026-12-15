// Wedding configuration.
// Vow ceremony in Hanoi (UTC+7, no DST).
export const WEDDING_START = '2027-12-19T16:00:00+07:00';
export const VENUE_UTC_OFFSET_MINUTES = 7 * 60;

// Couple-owned D1 Worker /invitations endpoint or private-sheet receiver.
// Without a receiver, guests share the address in a private message themselves.
export const RSVP_ENDPOINT = 'https://script.google.com/macros/s/AKfycbxJ9ai61xtwoteXXhqzYgrC3Rtp3Ab6Nt198HakHobq3HD5elQcFW2NXixtyphCByw/exec';

// Optional local audio override. Leave blank to use the invitation's embedded track.
export const MUSIC_SRC = '';
