/** ID of the hidden text, once per page, that tells screen readers a link opens a new tab. */
export const EXTERNAL_LINK_NOTE_ID = 'external-link-note';

export function isExternalHref(href: string): boolean {
  return /^https?:\/\//.test(href);
}
