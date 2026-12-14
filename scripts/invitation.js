import { mkdir, readFile, writeFile } from 'node:fs/promises';
import { invitationKey, readInvitation } from '../js/invitation.js';

const password = process.env.WEDDING_PASSWORD;
if (!password) throw new Error('Set WEDDING_PASSWORD for this process first.');
const source = '_private/invitation.html';
const output = 'assets/invitation.bin';
const action = process.argv[2];
if (action === 'open') {
  const html = await readInvitation(await readFile(output), password);
  await mkdir('_private', { recursive: true });
  await writeFile(source, html, { flag: 'wx' });
} else if (action === 'seal') {
  // Reject typos before replacing the file guests unlock with their existing password.
  await readInvitation(await readFile(output), password);
  const salt = crypto.getRandomValues(new Uint8Array(16));
  const iv = crypto.getRandomValues(new Uint8Array(12));
  const key = await invitationKey(password, salt);
  const html = await readFile(source);
  const encrypted = await crypto.subtle.encrypt({ name: 'AES-GCM', iv }, key, html);
  await writeFile(output, Buffer.concat([salt, iv, new Uint8Array(encrypted)]));
} else {
  throw new Error('Use node scripts/invitation.js open or seal.');
}
