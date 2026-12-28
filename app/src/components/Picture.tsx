import { useState } from 'react';

interface PictureProps {
  /** From exercises.json, for example "pictures/pull-up-start.webp". */
  src: string;
  alt: string;
  lazy?: boolean;
  className?: string;
}

/** An exercise picture. If it does not load, a plain box takes its place. */
export function Picture({ src, alt, lazy, className = '' }: PictureProps) {
  const [missing, setMissing] = useState<string>();
  const style = `picture ${className}`;
  if (missing === src) return <span className={style} role={alt ? 'img' : undefined} aria-label={alt || undefined} />;
  return <img className={style} src={import.meta.env.BASE_URL + src} alt={alt} width="512" height="512"
    loading={lazy ? 'lazy' : undefined} draggable={false} onError={() => setMissing(src)} />;
}
