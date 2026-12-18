import type { ReactNode } from "react";
import { WeddingPhoto, type WeddingPhotoName } from "./WeddingPhoto";

/** A legible overview beside a complete, uncropped image, rather than text over a background. */
export function PhotoBanner({ image, title, children }: {
  image: WeddingPhotoName; title: string; children?: ReactNode;
}) {
  return (
    <section className="photo-banner">
      <div className="photo-banner-text">
        <h2>{title}</h2>
        {children && <p>{children}</p>}
      </div>
      <WeddingPhoto image={image} className="photo-banner-image" priority />
    </section>
  );
}
