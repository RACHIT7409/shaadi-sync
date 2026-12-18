# Step 8b — Real photography, visible in full

Apply after Step 8. Extract the ZIP into the repository root (the directory containing `.git`, `backend` and `frontend`); overwrite matching files. First stop Vite with Ctrl+C and review/back up any uncommitted changes.

The ZIP contains only the revised UI source, credits, optional photo helper, and six real JPEGs. The photos are bundled, so no download script or remote photo URLs are needed. No backend changes or new npm dependencies.

## Verify

From the frontend folder:

```powershell
npm run build
npm run dev
```

Open http://localhost:5173. Check the home page, sign-in, a newly created sample's pre-solve screen, Guests, Tables, Guest QR and public guest finder. Test on narrow and wide windows. The seating map and all event operations remain unchanged.

The event header is solid indigo. Each photo has its own uncropped surface with readable copy alongside. QR stays on a solid white square. The guest finder displays a full entrance photo beside the search on desktop and below it on mobile.

Old Step 8 photo files may remain in `frontend/public/images`. These eight filenames are no longer referenced by the updated UI and can safely be removed if they were only used for Step 8: hero-tent.jpg, table-setting.jpg, diya.jpg, lights-bokeh.jpg, string-lights.jpg, banquet-hall.jpg, banquet-table.jpg, marigolds.jpg. Do not remove other photos.

When satisfied, commit the UI and its images, and push to trigger Amplify. No SAM deployment is necessary.
