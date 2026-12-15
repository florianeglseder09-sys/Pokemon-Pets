# Pokemon-Pets

Desktop-Pet mit Evoli und seinen Entwicklungen (Tkinter + Pillow).

Start: `pip install -r requirements.txt` und `python main.py`

## Eigene Frames / neue Pokémon hinzufügen

Jedes Pokémon hat einen eigenen Ordner in `assets/sprites/`:

```
assets/sprites/
  eevee/
    name.txt          (optional: Anzeigename im Dropdown, z. B. "Evoli")
    walk_01.png ... walk_20.png
    happy_01.png ...
    lay_01.png ...    (optional)
    falling_01.png ...
    sleep_01.png ...
  mein_pokemon/       <- neuer Ordner = erscheint automatisch in der Auswahl
    walk_01.png ...
```

- Zustände: `walk` (Pflicht), `happy` (Freuen), `lay` (Hinlegen), `falling` (Einschlafen, läuft 1x), `sleep` (Tiefschlaf, Schleife).
- Beliebig viele Frames pro Zustand; sie werden nach der Nummer im Dateinamen sortiert.
- Fehlt ein Zustand, wird ein Ersatz genommen (`happy`->`walk`, `falling`<->`sleep`). Ohne `lay` startet "Hinlegen" direkt das Einschlafen.
- PNGs mit transparentem Hintergrund, das Pokémon schaut nach **links** (wird beim Laufen nach rechts gespiegelt). Alle Frames eines Pokémon am besten gleich groß, Füße am unteren Rand.
- Bei der fertigen EXE: Ein Ordner `assets/sprites/` **neben der EXE** wird zusätzlich gelesen und hat Vorrang - neue Frames gehen also auch ohne neuen Build.

Aus Sprite-Sheets schneiden: `python tools/build_atlases.py <ordner_mit_sheets>`
