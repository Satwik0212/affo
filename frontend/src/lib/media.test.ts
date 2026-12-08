import { describe, expect, it } from 'vitest';
import { getAllowlistedYouTubeEmbedUrl } from './media';

describe('getAllowlistedYouTubeEmbedUrl', () => {
  it('accepts allowlisted HTTPS YouTube watch, short, shorts, and embed URLs', () => {
    expect(getAllowlistedYouTubeEmbedUrl('https://www.youtube.com/watch?v=dQw4w9WgXcQ')).toBe(
      'https://www.youtube-nocookie.com/embed/dQw4w9WgXcQ?rel=0'
    );
    expect(getAllowlistedYouTubeEmbedUrl('https://youtu.be/dQw4w9WgXcQ')).toBe(
      'https://www.youtube-nocookie.com/embed/dQw4w9WgXcQ?rel=0'
    );
    expect(getAllowlistedYouTubeEmbedUrl('https://youtube.com/shorts/dQw4w9WgXcQ')).toBe(
      'https://www.youtube-nocookie.com/embed/dQw4w9WgXcQ?rel=0'
    );
    expect(getAllowlistedYouTubeEmbedUrl('https://www.youtube-nocookie.com/embed/dQw4w9WgXcQ')).toBe(
      'https://www.youtube-nocookie.com/embed/dQw4w9WgXcQ?rel=0'
    );
  });

  it('rejects unsafe protocols, untrusted hosts, and invalid video IDs', () => {
    expect(getAllowlistedYouTubeEmbedUrl('http://www.youtube.com/watch?v=dQw4w9WgXcQ')).toBeNull();
    expect(getAllowlistedYouTubeEmbedUrl('javascript:alert(1)')).toBeNull();
    expect(getAllowlistedYouTubeEmbedUrl('data:text/html,<script>alert(1)</script>')).toBeNull();
    expect(getAllowlistedYouTubeEmbedUrl('https://evil.example/watch?v=dQw4w9WgXcQ')).toBeNull();
    expect(getAllowlistedYouTubeEmbedUrl('https://www.youtube.com/watch?v=bad')).toBeNull();
    expect(getAllowlistedYouTubeEmbedUrl(null)).toBeNull();
  });
});
