# Invitation Engine

Prepare a design once, then produce a personalised invitation in 1 to 2 seconds, as a phone image and a printable PDF. This is the rendering engine behind [eInvitații.ro](https://einvitatii.ro), a Romanian shop for children's birthday invitations.

![Five invitations rendered by the engine](docs/gallery.jpg)

All names, addresses and phone numbers in the examples are invented.

## The problem

Names, addresses and party details have very different lengths. The text has to fit a drawing that was never made for it, on ribbons, arcs and panels, with correct Romanian diacritics, and nobody checks each order by hand.

## How it works

```mermaid
flowchart LR
    A[Artwork] --> B[model.json<br/>text zones, fonts, limits]
    B --> C[Shared HTML template]
    D[Customer's text] --> E[Clean-up<br/>capitals, phone, date, diacritics]
    E --> C
    C --> F[Render in the browser]
    F --> G[Pixel checks]
    G --> H[PNG and PDF]
```

- **One design is one `model.json`.** The shared template handles blocks, curved text, outlines, gradients, rotation and optional fields.
- **Text never leaves its zone.** The engine tries one line, then two, from the largest size to the smallest allowed.
- **Every design is tested** with standard cases, from a short name to twins and the longest accepted address.
- **Pixel checks** catch text that touches the artwork or another text.

## Try it

```bash
pip install -r requirements.txt
cd motor
python randeaza.py ../modele/aniversare-7
```

The engine uses Microsoft Edge through Playwright. The images and the report appear in `modele/aniversare-7/teste/`. To render on a server, `gotenberg.py` sends the page to your own [Gotenberg](https://gotenberg.dev) instance.

## What is included

The engine and one complete design. The shop, its order system and the commercial designs are not part of this repository. Some helper scripts expect Illustrator files and several designs, so they will not run on the sample alone.

The sample uses [Amatic SC](https://github.com/googlefonts/AmaticSC), under the SIL Open Font License 1.1. Code comments are in Romanian.

## License

MIT

## Author

Designed by [Cristian Belean](https://cristianbelean.ro) and built with Claude Code and Codex.
