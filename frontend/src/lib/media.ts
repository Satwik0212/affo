const ALLOWED_YOUTUBE_HOSTS = new Set([
  'youtube.com',
  'www.youtube.com',
  'm.youtube.com',
  'youtu.be',
  'youtube-nocookie.com',
  'www.youtube-nocookie.com',
]);

const YOUTUBE_VIDEO_ID_RE = /^[A-Za-z0-9_-]{11}$/;

/**
 * Extracts a strict YouTube video ID from an allowlisted HTTPS YouTube URL
 * and returns a privacy-enhanced embed URL, or null for unsafe/unsupported URLs.
 */
export function getAllowlistedYouTubeEmbedUrl(rawUrl?: string | null): string | null {
  if (!rawUrl || !rawUrl.trim()) return null;

  let parsed: URL;
  try {
    parsed = new URL(rawUrl.trim());
  } catch {
    return null;
  }

  if (parsed.protocol !== 'https:') return null;

  const host = parsed.hostname.toLowerCase();
  if (!ALLOWED_YOUTUBE_HOSTS.has(host)) return null;

  const segments = parsed.pathname.split('/').filter(Boolean);
  let videoId: string | null = null;

  if (host === 'youtu.be') {
    videoId = segments[0] ?? null;
  } else if (parsed.pathname === '/watch') {
    videoId = parsed.searchParams.get('v');
  } else if (segments[0] === 'embed' || segments[0] === 'shorts') {
    videoId = segments[1] ?? null;
  }

  if (!videoId || !YOUTUBE_VIDEO_ID_RE.test(videoId)) return null;

  return `https://www.youtube-nocookie.com/embed/${videoId}?rel=0`;
}
