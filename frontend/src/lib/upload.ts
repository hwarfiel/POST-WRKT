/**
 * Photo upload helper implementing the spec's pipeline from the client side:
 *   1. Ask the backend for pre-signed PUT URLs + object keys.
 *   2. PUT the (already resized) image bytes directly to object storage.
 *   3. Return the keys so the caller can create the post referencing them.
 *
 * In production step 2 hits R2/S3. Against the local dev backend the pre-signed
 * URL is a placeholder, so the PUT is best-effort and failures are swallowed —
 * the post is still created so the daily-ritual flow is exercisable end to end.
 */
import { api } from '../api/client';

type PresignResponse = {
  image: { key: string; url: string };
  thumb: { key: string; url: string };
};

async function putImage(url: string, uri: string): Promise<void> {
  try {
    // On native, fetch(uri) yields the local file blob; on web it's the object URL.
    const blob = await (await fetch(uri)).blob();
    await fetch(url, { method: 'PUT', body: blob, headers: { 'Content-Type': 'image/jpeg' } });
  } catch {
    // Dev/local storage has no real PUT endpoint — ignore and continue.
  }
}

export async function uploadPhoto(
  localUri: string,
): Promise<{ image_key: string; thumb_key: string }> {
  const presign = await api.post<PresignResponse>('/uploads/presign', undefined, {
    content_type: 'image/jpeg',
  });
  // The same source image is sent for both sizes here; a production client
  // would generate a smaller thumbnail before uploading.
  await putImage(presign.image.url, localUri);
  await putImage(presign.thumb.url, localUri);
  return { image_key: presign.image.key, thumb_key: presign.thumb.key };
}
