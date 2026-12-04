# TODO

## Jyväskylä theme: land with lakes (not lakes with islands)
- The Jyväskylä map is currently generated as lake water with wooded islands, the same generator as the other themes.
- Wanted: the reverse, land with lakes. Forest and ground is the playable land, and the lakes are the water between them.
- Needs more generic support in the map generator: a map "style" (islands-in-sea vs land-with-lakes) that the theme selects. The rest of the mechanics stay the same.
- Status: deferred on purpose. Wait about 5 hours before starting this (the user asked for this delay).

## Blender coin faces
- Realistic coin faces are being rendered with Blender (static/coins/faces/, tools/coins/). Once they land, wire them into the theme records (coinBack / coin faces) and the centre overlay.

## Known gaps
- On 360 px phones the theme chooser covers the top of the map until the first throw.
- The die's landing clearance treats the compass and decorations as points.
- The Pages source must be set to "GitHub Actions" in repository settings.
- Walk through the goal port with the treasure: confirm the win in the browser.
