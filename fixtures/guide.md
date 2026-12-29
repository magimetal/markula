# Export a route

Choose a format for the `export` command.

- [GPX for GPS devices](/gpx)
- [GeoJSON for maps](/geojson)

```sh
for route in *.gpx; do
  trail export "$route" > "$route.json"
done
```

Existing files are overwritten.
