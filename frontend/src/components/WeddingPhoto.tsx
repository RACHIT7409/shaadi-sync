import { useState } from "react";

const photos = {
  "wedding-hero.jpg": { width: 1400, height: 933, alt: "Wedding reception tables beneath warm evening lights" },
  "wedding-login.jpg": { width: 1400, height: 933, alt: "Elegant wedding reception hall with round tables and floral arrangements" },
  "wedding-seating.jpg": { width: 1400, height: 2100, alt: "Elevated view of a banquet hall arranged with round tables and chairs" },
  "wedding-guests.jpg": { width: 1400, height: 931, alt: "Indian family gathered for a traditional wedding celebration" },
  "table-setup.jpg": { width: 1400, height: 933, alt: "Round wedding table with chairs, place settings and a floral centerpiece" },
  "wedding-welcome.jpg": { width: 1400, height: 2100, alt: "Indian wedding entrance framed by marigold garlands" },
} as const;

export type WeddingPhotoName = keyof typeof photos;

/** Real stock photography, shown at its original ratio. Missing photos never block the UI. */
export function WeddingPhoto({ image, priority = false, className = "" }: {
  image: WeddingPhotoName; priority?: boolean; className?: string;
}) {
  const [failed, setFailed] = useState(false);
  const photo = photos[image];
  if (failed) return null;
  return (
    <img
      className={`wedding-photo ${className}`}
      src={`/images/${image}`}
      width={photo.width}
      height={photo.height}
      alt={photo.alt}
      loading={priority ? "eager" : "lazy"}
      decoding="async"
      onError={() => setFailed(true)}
    />
  );
}
