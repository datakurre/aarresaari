# Aarrekartta

Suomenkielinen merirosvoteemainen aarrekarttapeli, jonka esikuvana on Pelikon lautapeli Afrikan tähti. Toteutettu Elmillä, toimii selaimessa ja puhelimessa (PWA, offline-tuki).

## Kehitysympäristö

```sh
devenv shell
```

Komennot (määritelty `devenv.nix`:ssä):

- `install` - asentaa npm-riippuvuudet (`vite`, `vite-plugin-elm`); muut komennot tekevät tämän itse tarvittaessa
- `dev` - Vite-kehityspalvelin osoitteessa http://localhost:8000/ (näkyy myös LAN:issa, jotta puhelimella voi testata kosketusta)
- `build` - tuotantobuild kansioon `dist/` (Vite + optimoitu Elm)
- `preview` - esikatselu valmiista `dist/`-kansiosta
- `watch` - Vite-palvelin ja `elm-test --watch` yhtä aikaa; testit ajetaan uudelleen jokaisella muutoksella
- `test` - `elm-test`
- `format` - `elm-format --yes src tests`

Kaikki sovelluksen tiedostot ovat `src/`:ssä (Elm) ja juuressa `index.html`. `static/` sisältää suoraan `dist/`:iin kopioidut tiedostot (manifest, kuvakkeet, `sw.js`).

## Julkaisu

`.github/workflows/pages.yml` rakentaa sivuston ja julkaisee sen GitHub Pagesiin jokaisella pushilla `main`-haaraan. Sivusto palvelee alipolusta (`/aarresaari/`), joten kaikki URLit ovat suhteellisia.

Huom: repositorion asetuksissa (Settings > Pages) lähteeksi on valittava **GitHub Actions**.
