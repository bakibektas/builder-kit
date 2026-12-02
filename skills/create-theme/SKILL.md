---
name: create-theme
description: Make a theme for the kit hub, the local page that shows every Builder project, when the user asks for one, for example "make my hub look like my brand" or "give the hub darker colours". Starts a theme with `trail.py theme new`, sets its design tokens and logo, runs `trail.py theme check` until it passes and shows the result. Needs the kit hub's tracker.
roles: on-request
---

# Create a theme

The kit hub's look comes from design tokens: named values such as `--kh-accent` for the main
colour or `--kh-radius-medium` for the corners of buttons. A theme is a small folder in
`~/.builder/themes/` that sets some tokens and inherits the rest from the theme it extends.
The tracker's `THEMING.md` explains the tokens, the folder and the checks, and lists every
token with its meaning.

Use the Python and the tracker folder the kit hub was installed with (the tracker guide names
them: `~/.builder/python/` and `builder-kit/tracker-<version>/` in the assistant's settings
folder). Each command below runs as `<python> <tracker folder>/trail.py ...`.

## Steps

1. **Ask what the user wants, in one message.** The look in a few words, any brand colours as
   hex values, a font the computer has, and whether to use their logo. Say why you ask: the
   theme is built from these. Take a link or file they give you as the source of colours and
   logo; never download fonts, because the hub loads nothing from the internet.
2. **Read `THEMING.md`** beside `trail.py`, at least "Three layers of tokens", "What theme.css
   may hold" and "Logo and name". Prefer semantic tokens such as `--kh-accent`,
   `--kh-surface-page` and `--kh-text-primary`: one change then reaches every element. Set a
   component token only for a change to one element.
3. **Start the theme.** Choose a short name of small letters, digits and hyphens, such as
   `my-brand`, then run `trail.py theme new my-brand --from default`. Start from `contrast`
   instead when the user wants strong contrast. The command creates the folder with
   `theme.css` and `theme.md`; fill in `- Author:` and `- Description:` in `theme.md`.
   Appearance can also add a theme with the + button. That one is a full copy of the default theme's tokens, so a later update of the default does not change it. `theme new` stays a short starter.
4. **Set the tokens** in `theme.css`. Give every colour role a light value and a dark value,
   in the light and the dark block. Keep text readable: dark text on light surfaces, light text
   on dark ones. Never put `url()`, braces or semicolons inside a value.
5. **Add the logo** when the user wants one: save it in the theme folder as `logo.svg`
   (at most 200 KB) or a raster such as `logo.png` (at most 512 KB). An SVG drawn with `fill="currentColor"` takes the theme's text
   colour. To show the logo for every theme instead, save it as `~/.builder/brand/logo.svg`
   and set Logo to "Your logo" under Settings, Appearance.
6. **Check it.** Run `trail.py theme check my-brand`. Fix each error it prints, such as low
   contrast or a token with only a light value, and run it again until it ends with "passes
   every check". Never weaken a colour the user asked for without saying so; propose the
   nearest colour that passes and let the user choose.
7. **Show it.** Tell the user to choose the theme under Settings, Appearance, Theme, and that
   it shows after the next render or when the hub opens from its shortcut. Render one project
   yourself if that is part of your usual hub routine. Ask whether anything should change.

## Rules

- Write only inside `~/.builder/themes/<name>/` and, when the user asked for their own logo,
  `~/.builder/brand/`. Never change the kit's themes in the tracker folder: an update replaces
  them.
- A theme the user already has is theirs. Change it only when they ask, and say what you
  changed.
- The name and logo in the header are settings, not part of a theme: Product name, Logo and
  Show logo under Settings, Appearance, Name and logo.
