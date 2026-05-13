# Location Privacy

This project supports optional GPS extraction and location storage for pothole detections. Location data can be sensitive and should be handled carefully.

## Stored Fields

- Latitude
- Longitude
- Road name
- Area name
- City
- State
- Country
- Pincode
- Location source
- Duplicate group id

## Privacy Defaults

- Public map responses should not expose exact GPS by default.
- The map endpoint masks coordinates unless exact access is authorized.
- Exact GPS access can be controlled through environment configuration and an access token.

## Risks

- Exact coordinates may reveal sensitive road infrastructure, patrol routes, or user travel patterns.
- Reverse geocoded addresses can become personally or operationally identifying in small areas.
- Duplicate clustering may reveal repeated visits to the same location.

## Recommended Practices

- Keep `GPS_PUBLIC_EXACT_ENABLED=false` unless there is a clear operational need.
- Use `GPS_ACCESS_TOKEN` for any admin workflow that needs exact map coordinates.
- Minimize public sharing of raw uploads when GPS is embedded in EXIF metadata.
- Remove or redact coordinates before publishing open datasets unless explicit consent and policy approval exist.
