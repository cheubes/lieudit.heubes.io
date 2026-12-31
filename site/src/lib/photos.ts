import type { Photo } from '../content/published';

/** Address of a photo on the site: a photo that changes has a new one (data-model.md, section 5). */
export function photoPath(photo: Pick<Photo, 'place_id' | 'copy_sha256'>): string {
  return `/photos/${photo.place_id}-${photo.copy_sha256.slice(0, 8)}.webp`;
}
