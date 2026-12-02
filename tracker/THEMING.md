# Kit hub themes

A theme decides how the kit hub looks: its colours, its type, its corners and shadows, and its logo. The hub is one
page, and the way it looks comes from about a thousand named values called design tokens. A theme is a small folder
that sets some of those tokens. You can choose a theme, ask your assistant to make one for your brand, or change a
single token.

This guide explains the tokens, the theme folder, the logo and name settings, the checks a theme must pass, and the
class names of the page's components. The full list of tokens is at the end. Why the hub looks and behaves as it does,
choice by choice, is in [DESIGN.md](DESIGN.md); read it before you change a deliberate choice.

## Choose, make and check a theme

Open the hub's settings with the gear at the top right and choose **Appearance**, then **Theme**. The kit has two
themes: **Default**, and **High contrast** with black and white surfaces, strong edges and a thick focus ring. Your
own themes appear in the same list. The + button beside the theme selector creates `~/.builder/themes/<name>/` as a full copy of the default theme's tokens, so a later update of the default does not change it, and its theme.md still extends default. `theme new` stays a short starter.

To make a theme, ask your assistant, for example "make my kit hub look like my brand". It follows the kit's
create-theme skill, which uses the commands below. You can also run them yourself, with the Python and tracker folder
from the [tracker guide](README.md#copy-the-tracker):

| Command | What it does |
| --- | --- |
| `trail.py theme new my-brand --from default` | Creates `~/.builder/themes/my-brand/`, a theme that starts from another one |
| `trail.py theme check my-brand` | Checks the theme and prints each problem; it ends with an error when one remains |
| `trail.py theme tokens` | Prints every token with its default and meaning, the same list as at the end of this guide |

A new or changed theme shows in the hub from its next render, or when the hub opens from its shortcut.

## Three layers of tokens

Every token is a CSS custom property whose name starts with `--kh-`. The tokens come in three layers, and each layer
points at the one below it:

- **Base tokens** are the raw material: colour ramps such as `--kh-color-blue-600`, the type scale `--kh-size-1` to
  `--kh-size-6`, font families, weights, line heights, the spacing scale `--kh-space-1` to `--kh-space-8`, corner
  radii, border widths, shadows, durations and the focus ring's width.
- **Semantic tokens** name a role and point at a base token: surfaces (`--kh-surface-page`, `--kh-surface-panel`,
  `--kh-surface-raised`, `--kh-surface-sunken`, `--kh-surface-overlay`), text (`--kh-text-primary`,
  `--kh-text-secondary`, `--kh-text-muted`, `--kh-text-inverse`, `--kh-text-link`), borders, states (needs you, good,
  warning, bad, info), interaction (hover, pressed, selected, disabled), the accent, elevation (raised, panel,
  pressed, overlay), the chart colours `--kh-data-1` to `--kh-data-8`, and the type roles such as
  `--kh-type-label-size`.
- **Component tokens** belong to one element of the page and point at semantic tokens: `--kh-button-primary-bg`,
  `--kh-tab-indicator-selected`, `--kh-chart-series-3`. Changing one restyles that element and nothing else.

So a theme can work at the level it needs. Change `--kh-accent` and every element that uses the accent follows.
Change `--kh-button-primary-bg` and only primary buttons change.

## The default theme's look

The default theme follows a few rules, and a theme that keeps them stays easy to read:

- **One type scale.** Six sizes, all tied to the Text size setting: 12 px for meta text, 14 px for every piece of
  interface text (body, labels, controls, tables), 15 px for long reading text and titles inside a section, 20 px for
  section titles, 24 px for page titles and 28 px for large figures. Titles and large figures use the display family
  `--kh-font-display`; everything else uses `--kh-font-text`. A label differs from a value by weight, not by size.
- **Three surfaces.** The page is a light grey, a panel is a white sheet on it with a hairline edge and a soft
  shadow, and a raised control sits on a panel with a darker edge and a small shadow. A sunken surface is a well:
  the search box, the track of a segmented control, code. In dark mode a higher surface is a lighter grey.
- **Controls look like what they do.** A button is raised and acts. A segmented control is a well with the chosen
  choice raised in it, and chooses one of a few. An input has an inner shadow and takes typing. Main tabs carry a
  line under the one on show, and sub tabs inside a tab are pills. A link has the link colour and gains its
  underline under the pointer. A row that opens has an arrowhead that turns down. Text that does nothing has none of
  these.
- **One accent.** `--kh-accent` marks the main action and what is switched on, and `--kh-state-needs-you` marks what
  waits for the user. State colours (good, warning, bad) mark state and nothing else. Chart colours are a separate
  set, `--kh-data-1` to `--kh-data-8`.
- **One rhythm.** Gaps come from the spacing scale, every control is `--kh-control-height` tall, and a row reaches
  `--kh-table-row-inset` past its text, so its background has air while its text stays on the panel's edge line.

## How tokens are named

A name has the parts `--kh-<element>-<part>-<state>`, and leaves out the parts it does not need:

| Part | Examples |
| --- | --- |
| element | `button-primary`, `input`, `tab`, `table-row`, `chart`, `surface`, `text`, `type-label` |
| part | `bg` (background), `text`, `border`, `indicator`, `track`, `thumb`, `mark`, `placeholder`, `size`, `weight` |
| state | none for an element at rest, then `hover`, `pressed`, `focus`, `selected`, `disabled`, `open` or `invalid` |

For example, `--kh-button-secondary-border-hover` is the border of a secondary button under the pointer, and
`--kh-type-section-title-size` is the size of section titles.

Every interactive element has colour tokens for each state it can be in, and every element with text has six type
tokens: `family`, `size`, `weight`, `leading` (line height), `tracking` (letter spacing) and `case` (`none`,
`uppercase` or `lowercase`).

## Light and dark

The hub follows the computer's light or dark mode, or the choice under Appearance, **Light or dark**. A colour role
therefore has two values, one for each mode; a size, a family or a component token has one value for both. The
default theme sets the light and the dark value of every semantic colour, and component tokens point at those, so a
theme that changes only semantic colours gets both modes right.

## The theme folder

A theme is a folder. The kit's themes are in `tracker/themes/`, and yours are in `~/.builder/themes/`. A theme of
yours with the same name as a kit theme takes its place. A folder reached through a link is ignored.

| File | What it holds |
| --- | --- |
| `theme.css` | The token values the theme sets |
| `theme.md` | Its name as the first heading, then the lines `- Author:`, `- Description:`, `- Version:` and `- Extends:` |
| `logo.svg` or `logo.png` | Optional: the theme's logo for the header |

`- Extends:` names the theme this one builds on, usually `default`. A theme sets only the tokens it changes and
inherits every other one from the theme it extends, and so on down to the kit's default theme, which sets them all. A
theme without a logo uses the logo of the theme it extends.

A folder name uses small letters, digits and hyphens, at most 40 characters, such as `my-brand`.

### What theme.css may hold

`theme.css` has up to three blocks. Each holds only lines of the form `--kh-name: value;`:

```css
:root {
  /* values for both modes */
}
:root[data-theme="light"] {
  /* the light value of each colour role */
}
:root[data-theme="dark"] {
  /* the dark value of each colour role */
}
```

A token set in the light block must also be set in the dark block, and the other way round. A value may be a colour
(`#1b5fcc`, `rgb()`, `hsl()`), a size, a number, a list of font names in quotes, `calc()`, a shadow, an easing, or
`var(--kh-...)` pointing at another token. A value never holds `url()`, braces, semicolons, angle brackets, a
backslash or `@`, so a theme cannot load anything from outside the page or change anything but tokens. A line that
breaks these rules is left out, and `theme check` names it.

The fonts are the computer's own, because the hub loads nothing from the internet. Name a font the computer has, and
end the list with a generic family such as `sans-serif`. The default display family names Bahnschrift (Windows) and
DIN Alternate (macOS) first, and falls back to the text family on a computer that has neither.

## Logo and name

The header shows a logo and a name. The default logo is the "b" of baki.io, the mark of its maker: [TRADEMARKS.md](../TRADEMARKS.md) lets you use it as the kit hub's
logo, not as the mark of your own product, so a white-label hub uses your own. It takes the theme's text colour, and its
dot takes the accent. Under **Appearance**, **Name and logo**, you can change both, so the hub carries your own brand:

| Setting | Values | In `~/.builder/hub-settings.md` |
| --- | --- | --- |
| Name | 1 to 40 characters, shown in the header and the browser tab | `- Product name: Kit hub` under `## Appearance` |
| Logo | the theme's logo, or your own | `- Logo: theme` or `- Logo: brand` |
| Show the logo | on or off | `- Show logo: yes` or `- Show logo: no` |
| Show the name | on or off; the logo, the name or both, one always stays on | `- Show name: yes` or `- Show name: no` |

The Appearance logo row shows the logo in use. Edit chooses an image (SVG, PNG, JPEG, WebP, GIF, AVIF or ICO), a bundled symbol, or the kit logo, and there is no size limit for the person. A large photo is cropped and shrunk in the browser. The service still refuses a stored file above 512 KB. It reads the type from the content, cleans an SVG of scripts and outside links, saves the one file in `~/.builder/brand/` (for example `logo.svg` or `logo.png`), chooses it, and builds the hub page again. Use the kit logo to go back. A file copy of the hub cannot save, so there the field is off.

Your own logo is one file in `~/.builder/brand/`, such as `logo.svg`, `logo.webp`, `logo.png`, `logo.jpg`, `logo.gif`, `logo.avif` or `logo.ico`. The name `Kit hub` shows in the
hub's Language; any other name shows as you wrote it.

The page carries every logo inside itself. A raster goes in as it is, up to 512 KB. An SVG, up to 200 KB, is rebuilt from
a short list of shapes and attributes before it goes in: scripts, event attributes such as `onload`, styles, links to
anything outside the file, foreign objects and images are removed, and an SVG that declares a document type or
entities is refused. Each `id` is renamed with a `kh-logo-` prefix, so a logo cannot take the name of an element of the
page. To give an SVG logo the theme's colours, draw it with `fill="currentColor"`; a shape with `data-kh="dot"` takes
the colour of `--kh-logo-dot`. `--kh-logo-motion` can make that dot breathe with the value
`kh-logo-pulse 3s ease-in-out infinite`; the page never moves it when the computer or the setting asks for reduced
motion.

## Token overrides, accent and text size

These settings change tokens. On a kit theme they sit on top of it. On a theme of your own, Adjust the theme changes that theme:

- **Accent colour** under Appearance sets `--kh-accent` and `--kh-focus-color` for both modes. Text on the accent is
  `--kh-accent-text`, white in the default theme, so choose an accent dark enough for white text.
- **Text size** sets `--kh-size-base`, and every type size follows it.
- **Adjust the theme** in Settings, Appearance, is an expander of every token, in groups. A change saves itself soon after you stop editing and shows on the page at once. On a kit theme it is a token override; on a theme of your own it changes that theme.
- **Token overrides** set any single token over a kit theme. They are lines under `## Token overrides` in
  `~/.builder/hub-settings.md`: `- --kh-radius-medium: 2px` for both modes, or `- dark --kh-accent: #88aaff` for one
  mode. Appearance lists them and changes them when the hub was opened from its shortcut. When the hub is opened as a file, settings that only change the view stay in the browser, and every other control is off.

The page lays these over the chosen theme in this order: the default theme, the chosen theme, the token overrides, and
then the accent and text size.

## The checks

`trail.py theme check <name>` reads the theme with everything it inherits and reports:

- a line of `theme.css` that is not a token declaration, or holds a value that is not allowed;
- a token name the kit does not have;
- a token set for one mode only;
- a `var()` that points at a token nobody defines, or a token that points at itself;
- text that does not reach WCAG AA contrast, 4.5 to 1, against its surface in either mode: the primary, secondary
  and muted text on every surface, links, state colours, and the text of buttons, chips, badges, inputs, tooltips,
  dialogs and the other components against their own backgrounds;
- a control edge or the focus ring below 3 to 1 against the page;
- quiet text below 4.5 to 1 on the page, panels, raised surfaces and dialogs: help lines, meta text, labels, empty
  states, notes, chart legends and code;
- a text size below the floor at the smallest or the largest text size a user can pick (13 and 18 pixels): text meant
  to be read needs at least 14 pixels, and only the micro labels inside a badge, a counter or the notification circle
  (`--kh-type-micro-size`, `--kh-counter-size`, `--kh-notify-size`) may go down to 12. The type scale holds the floor
  itself (`--kh-size-floor` and `--kh-size-floor-micro` inside `max()`), so a theme that only changes colours keeps
  it;
- neighbouring chart colours, series 1 to 8 and the three assistants, that look too alike: the check measures their
  difference in the OKLab colour space with normal vision and with simulated red and green colour blindness;
- a logo above 512 KB, a logo whose bytes are not an SVG, PNG, JPEG, WebP, GIF, AVIF or ICO, or an SVG that loses parts when it is cleaned.

The kit's own themes pass every check, and a test keeps it so.

## Component class names

The page's elements use fixed class names, and each uses its own component tokens. A design that targets the hub
styles these classes through the tokens; it never needs to change the page's markup.

| Element | Class names | Tokens |
| --- | --- | --- |
| Header, logo and name | `.khead`, `.kbar`, `.kname`, `.kh-logo`, `.kproduct` | `--kh-header-*`, `--kh-logo-*`, `--kh-product-name-*` |
| Page, section and subsection titles | `h1`, `h2`, `h3`, `h4`, `.ph` | `--kh-page-title-*`, `--kh-section-title-*`, `--kh-subsection-title-*` |
| Body, reading, meta, label and help text | `body`, `.md`, `.desc`, `.muted`, `.wlab`, `.sp-help` | `--kh-body-*`, `--kh-reading-*`, `--kh-meta-*`, `--kh-label-*`, `--kh-help-*` |
| Links | `a`, and quiet links in rows such as `.backlink` | `--kh-link-*`, `--kh-link-quiet-*` |
| Buttons | `button` (secondary), `button.primary`, `button.ghost`, `button.quiet` (an action written as a link), `button.danger`, `a.btn`, `.wtable .wans a` (a small primary button) | `--kh-button-*` |
| Icon buttons | `.gear`, and the bare info mark `.ib` | `--kh-icon-button-*`, `--kh-info-*` |
| Switches, checkboxes and radio buttons | `input.kh-switch`, `input[type=checkbox]`, `input[type=radio]` | `--kh-switch-*`, `--kh-checkbox-*`, `--kh-radio-*` |
| Segmented controls | `.seg` (the well), `.seg button` | `--kh-segmented-*` |
| Text inputs, text areas, number inputs | `input`, `textarea`, `input[type=number]` | `--kh-input-*`, `--kh-textarea-*`, `--kh-number-input-*` |
| Selects and menus | `select`, `#kit-results` | `--kh-select-*`, `--kh-menu-*`, `--kh-menu-item-*` |
| Search box | `.ksearch input`, `kbd`, `mark` | `--kh-search-*`, `--kh-kbd-*`, `--kh-highlight-*` |
| Chips, tags, badges, counters | `button.chip`, `.fbar button.chip`, `.chip` (not a button: drawn as a tag), `.tag`, `.sp-badge`, `.cnt`, `.obadge` | `--kh-chip-*`, `--kh-filter-chip-*`, `--kh-tag-*`, `--kh-badge-*`, `--kh-counter-*` |
| Tabs and sub tabs | `.tablist.main button`, and inside a tab `.tablist button` | `--kh-tablist-*`, `--kh-tab-*`, `--kh-subtab-*` |
| Tables | `table`, `th`, `td`, `td.n`, `.ptable`, `table.xtable`, a plan's task table `table.tasks` | `--kh-table-header-*`, `--kh-table-row-*`, `--kh-table-number-*` |
| Expandable rows | `details > summary`, `details.plan`, `button.xt`, the details row `table.xtable tr.xd` | `--kh-disclosure-*`, `--kh-disclosure-body-*` |
| Panels, cards and the totals strip | `.waiting`, `.projects`, `.tabgroup.main`, `.strip`, `.schart`, `.fig`, `.planbody`, `.askcard` | `--kh-panel-*`, `--kh-card-*`, `--kh-totals-*` |
| Task and progress bars, status dots | `.tbar`, `.bar`, `.kh-progress`, `.st` | `--kh-taskbar-*`, `--kh-progress-*`, `--kh-status-dot-*` |
| Charts and legends | `.chart`, `.clegend`, `.legend`, `.ctip`, and colour marks `.sw-series-1` to `.sw-series-8`, `.sw-assistant-*`, `.sw-model-*`, `.sw-context-*` | `--kh-chart-*`, `--kh-legend-*`, `--kh-chart-tooltip-*` |
| The instructions table and its token bar | `.ibar`, `.ibar-part`, `.ibar-tip`, `.ileg`, `.sp-itable`, `.sp-ithead`, `.sp-gmark`, `.sp-iweight`, and the group colour marks `.sw-instr-*` | `--kh-chart-instr-*` (one colour per group: Global, the three roles and On request, told apart by `trail.py theme check` like the series), `--kh-instr-*` |
| Decision map | `svg.sv`, `.mm` | `--kh-diagram-*` |
| Tooltips | `.pop`, `.infop`, `.mmpop` | `--kh-tooltip-*` |
| Dialogs and settings | `.sp-ov`, `.sp`, `.sp-head`, `.sp-nav button`, `.sp-row`, `.cdlg`, `.aviewer` | `--kh-dialog-*`, `--kh-settings-nav-*`, `--kh-settings-category-*`, `--kh-settings-row-*` |
| Toasts and notes | `.sp-msg`, `.kh-toast`, `.kh-note`, `.sp-confirm`, `.note` | `--kh-toast-*`, `--kh-note-*`, `--kh-note-error-*` |
| Empty states | `.empty` | `--kh-empty-*` |
| Code and quotes | `code`, `pre`, `.sp-cmd`, `blockquote` | `--kh-code-*`, `--kh-quote-*` |
| Scrollbars, focus ring, motion | every element | `--kh-scrollbar-*`, `--kh-focus-ring-*`, `--kh-motion-*` |

## Controls of the fix round

These component tokens give the newer controls their look; each has its group in the token list below.

| Group | What it draws |
| --- | --- |
| Notification badge (`--kh-notify-*`) | the yellow circle on the settings button and beside Kit setup, counting changes to review |
| Entry mark (`--kh-mark-*`) | the New mark on an entry added since the last compaction, and the Compacted mark on a summary line |
| Project link (`--kh-plink-*`) | a project's name in the projects table, drawn as the control that opens it |
| Back button (`--kh-back-*`) | All projects and All research |
| Sub tab (`--kh-subtab-*`, with `-indicator`) | second-level tabs, underlined like the main tabs |
| Colour control (`--kh-colour-*`) | the swatch beside a colour code in every colour setting |
| Expanding row (`--kh-krow-*`) | a change to review and a step of the install plan, which open in place |
| Settings page (`--kh-settings-nav-width`, `--kh-settings-label-width`) | the section list and the label column |
| Table (`--kh-table-max-height`, `--kh-table-header-sticky-bg`) | a long table scrolling in its own box under a header that stays in view |
| Attention (`--kh-attention`, `-text`, `-surface`, `-strong`) | the semantic colours the badge and the New mark use |
| Instructions table (`--kh-chart-instr-*`, `--kh-instr-*`) | the token bar of Settings > Instructions with a colour per group (Global, Orchestrator, Helper, Reviewer, On request), the mark in that colour at the start of each row, and the small weight bar of each row |

## How the page is built

The tracker assembles the hub from parts in `tracker/templates/`: the page shell `hub.html`, the header in
`components/header.html`, the styles `styles/languages.css` and `styles/base.css`, and one script per feature in
`scripts/`. `base.css` holds the structure, layout and components, and uses tokens for every colour, type size, family,
radius, shadow and duration; a test fails on any raw value there. Colours and type reach it through semantic and
component tokens only. `languages.css` holds the fonts that supply letters the theme's font lacks for each pack
language, and the taller line heights some scripts need. The page's own markup has no inline styles except computed
widths, such as the length of a bar.

When the hub is built, the default theme, the chosen theme, the token overrides and the Appearance values go into the
page as style sheets of their own, and every other theme goes in too, so a choice under Appearance shows at once. The
page stays one file and loads nothing.

## A small theme

This theme, `~/.builder/themes/forest/`, changes the accent and the page surface and draws corners a little rounder.
Everything else comes from the default theme. It sets `--kh-accent-text` together with the accent, because its dark
accent is a light green that needs dark text on it.

`theme.md`:

```markdown
# Forest

- Author: Ada
- Description: Calm greens for the kit hub.
- Version: 1
- Extends: default
```

`theme.css`:

```css
:root {
  --kh-radius-medium: 8px;
  --kh-radius-large: 12px;
}
:root[data-theme="light"] {
  --kh-accent: #2f6b3a;
  --kh-accent-hover: #24552d;
  --kh-accent-text: #ffffff;
  --kh-surface-page: #f4f7f2;
}
:root[data-theme="dark"] {
  --kh-accent: #8fd19a;
  --kh-accent-hover: #b2e3ba;
  --kh-accent-text: #0d1f11;
  --kh-surface-page: #121812;
}
```

Run `trail.py theme check forest`, then choose Forest under Settings, Appearance, Theme.

## Every token

Each table lists one group of tokens with its default in the default theme: one value for both modes, or a light and
a dark value. The command `trail.py theme tokens` prints the same list.

### Base: neutral colour ramp

| Token | Default | Meaning |
| --- | --- | --- |
| `--kh-color-neutral-0` | `#ffffff` | White. |
| `--kh-color-neutral-25` | `#fafbfc` | Almost white. |
| `--kh-color-neutral-50` | `#f5f6f8` | The lightest grey: a quiet band on a white panel. |
| `--kh-color-neutral-100` | `#eef0f3` | A very light grey: the light page. |
| `--kh-color-neutral-150` | `#e5e8ec` | A light grey: wells and tracks on light surfaces. |
| `--kh-color-neutral-200` | `#dcdfe4` | A light grey for hairlines. |
| `--kh-color-neutral-300` | `#c5cad1` | A pale middle grey. |
| `--kh-color-neutral-400` | `#9aa1ab` | A middle grey. |
| `--kh-color-neutral-450` | `#7d848e` | A middle grey that holds 3 to 1 on the light page. |
| `--kh-color-neutral-500` | `#757b85` | A darker middle grey. |
| `--kh-color-neutral-550` | `#6b727c` | A grey that holds 3 to 1 on dark surfaces. |
| `--kh-color-neutral-600` | `#59606a` | A dark grey for quiet text on light surfaces. |
| `--kh-color-neutral-700` | `#424851` | A dark grey. |
| `--kh-color-neutral-750` | `#363b43` | A very dark grey. |
| `--kh-color-neutral-800` | `#2b3037` | A very dark grey for hairlines on dark surfaces. |
| `--kh-color-neutral-825` | `#252a30` | A dark grey: what is under the pointer on dark surfaces. |
| `--kh-color-neutral-850` | `#1e2227` | A dark surface grey: raised controls on dark surfaces. |
| `--kh-color-neutral-900` | `#181b1f` | Near black: main text, and panels on dark pages. |
| `--kh-color-neutral-925` | `#111316` | Near black for dark pages. |
| `--kh-color-neutral-950` | `#0b0d0f` | The darkest grey. |
| `--kh-color-neutral-1000` | `#000000` | Black. |

### Base: accent colour ramps

| Token | Default | Meaning |
| --- | --- | --- |
| `--kh-color-blue-50` | `#eaf1fd` | The palest blue. |
| `--kh-color-blue-100` | `#cfdfff` | A pale blue. |
| `--kh-color-blue-200` | `#a9c6ff` | A light blue. |
| `--kh-color-blue-300` | `#79a6ff` | A bright blue for dark surfaces. |
| `--kh-color-blue-400` | `#338ced` | Chart blue for dark surfaces. |
| `--kh-color-blue-450` | `#257de0` | Chart blue for light surfaces. |
| `--kh-color-blue-500` | `#3470e2` | A bright blue fill for dark surfaces, under the pointer. |
| `--kh-color-blue-550` | `#2862d4` | The blue fill of main actions on dark surfaces; white text holds on it. |
| `--kh-color-blue-600` | `#1b5fcc` | The kit's blue. |
| `--kh-color-blue-700` | `#174ea6` | A deep blue. |
| `--kh-color-blue-800` | `#123f87` | A very deep blue. |
| `--kh-color-blue-900` | `#1d2a44` | A blue-grey for dark surfaces. |
| `--kh-color-blue-950` | `#172238` | The darkest blue-grey. |
| `--kh-color-green-50` | `#e6f4ea` | The palest green. |
| `--kh-color-green-300` | `#56c47e` | A bright green for dark surfaces. |
| `--kh-color-green-450` | `#0aac23` | Chart green for dark surfaces. |
| `--kh-color-green-550` | `#008a17` | Chart green for light surfaces. |
| `--kh-color-green-600` | `#1e7a3c` | A deep green. |
| `--kh-color-green-950` | `#13291b` | The darkest green. |
| `--kh-color-amber-50` | `#fdf6e8` | The palest amber. |
| `--kh-color-amber-300` | `#e0a83c` | A bright amber for dark surfaces. |
| `--kh-color-amber-600` | `#8f5d00` | A deep amber. |
| `--kh-color-amber-950` | `#2e240f` | The darkest amber. |
| `--kh-color-red-50` | `#fcebe9` | The palest red. |
| `--kh-color-red-300` | `#ff7f73` | A bright red for dark surfaces. |
| `--kh-color-red-400` | `#eb6263` | Chart red for dark surfaces. |
| `--kh-color-red-450` | `#ec4647` | Chart red for light surfaces. |
| `--kh-color-red-600` | `#bf3a30` | A deep red. |
| `--kh-color-red-700` | `#9c2c24` | A darker red. |
| `--kh-color-red-950` | `#341a18` | The darkest red. |
| `--kh-color-orange-400` | `#f47230` | Chart orange for light surfaces. |
| `--kh-color-orange-500` | `#e76624` | Chart orange for dark surfaces. |
| `--kh-color-aqua-400` | `#00b894` | Chart aqua for light surfaces. |
| `--kh-color-aqua-500` | `#00a888` | Chart aqua for dark surfaces. |
| `--kh-color-yellow-400` | `#f2a600` | Chart yellow for light surfaces. |
| `--kh-color-yellow-500` | `#d28e05` | Chart yellow for dark surfaces. |
| `--kh-color-magenta-300` | `#ee7fac` | Chart magenta for light surfaces. |
| `--kh-color-magenta-500` | `#e24d8b` | Chart magenta for dark surfaces. |
| `--kh-color-violet-300` | `#9887ef` | Chart violet for dark surfaces. |
| `--kh-color-violet-500` | `#6a4ce2` | Chart violet for light surfaces. |

### Base: font families

| Token | Default | Meaning |
| --- | --- | --- |
| `--kh-font-text` | `"Segoe UI Variable Text", "Segoe UI", -apple-system, "Helvetica Neue", Arial, sans-serif` | The family for words. The system's own interface font, so the page loads nothing. |
| `--kh-font-display` | `"Bahnschrift", "DIN Alternate", "Segoe UI Variable Display", "Segoe UI", -apple-system, "Helvetica Neue", Arial, sans-serif` | The family for titles and large figures: the lettering of road and trail signs where the computer has it, else the text family. |
| `--kh-font-numbers` | `var(--kh-font-display)` | The family for large figures. Numbers in tables use the text family. |
| `--kh-font-code` | `"Cascadia Mono", "SF Mono", Consolas, "Liberation Mono", monospace` | The family for code, paths and commands. |

### Base: type scale

| Token | Default | Meaning |
| --- | --- | --- |
| `--kh-size-base` | `15px` | The reference size, and the size of long reading text. Settings, Appearance, Text size replaces it; every other size follows it. |
| `--kh-size-floor` | `14px` | The least size of any text meant to be read: help lines, paths, dates, table cells, chart labels. The theme check refuses less. |
| `--kh-size-floor-micro` | `12px` | The least size of a repeated micro label such as a badge count; nothing goes below it. |
| `--kh-size-1` | `max(var(--kh-size-floor-micro), calc(var(--kh-size-base) * 12 / 15))` | Micro labels only: badge and counter numbers. 12 px at the default text size. |
| `--kh-size-2` | `max(var(--kh-size-floor), calc(var(--kh-size-base) * 14 / 15))` | The one size of interface text: body, labels, controls, tables, lists, help and meta text. 14 px, never less. |
| `--kh-size-3` | `max(var(--kh-size-floor), calc(var(--kh-size-base) * 1))` | Long reading text, and titles inside a section. 15 px. |
| `--kh-size-4` | `calc(var(--kh-size-base) * 20 / 15)` | Section titles. 20 px. |
| `--kh-size-5` | `calc(var(--kh-size-base) * 24 / 15)` | Page titles. 24 px. |
| `--kh-size-6` | `calc(var(--kh-size-base) * 28 / 15)` | Large figures. 28 px. |
| `--kh-weight-regular` | `400` | Regular weight. |
| `--kh-weight-medium` | `500` | Medium weight. |
| `--kh-weight-bold` | `600` | Bold weight, used for titles. |
| `--kh-leading-tight` | `1.25` | Line height for titles and figures. |
| `--kh-leading-normal` | `1.45` | Line height for body text. Taller for scripts that need it. |
| `--kh-leading-loose` | `1.6` | Line height for long reading text. |
| `--kh-tracking-tight` | `-0.005em` | Letter spacing for large titles. |
| `--kh-tracking-normal` | `0` | Normal letter spacing. |
| `--kh-tracking-wide` | `0.02em` | Letter spacing for small text that needs air. |
| `--kh-figures-tabular` | `tabular-nums` | Figures of equal width, so columns of numbers line up. |
| `--kh-figures-normal` | `normal` | Figures as the font draws them. |

### Base: space, size and shape

| Token | Default | Meaning |
| --- | --- | --- |
| `--kh-space-1` | `2px` | Hairline gaps. |
| `--kh-space-2` | `4px` | Tight gaps inside a control. |
| `--kh-space-3` | `6px` | Small gaps between controls. |
| `--kh-space-4` | `8px` | The default gap. |
| `--kh-space-5` | `12px` | Padding inside panels and rows. |
| `--kh-space-6` | `16px` | Gaps between groups. |
| `--kh-space-7` | `24px` | Gaps between sections. |
| `--kh-space-8` | `32px` | Large gaps between page regions. |
| `--kh-control-height` | `32px` | The one height of buttons, inputs, selects and segmented controls. |
| `--kh-control-height-small` | `24px` | The height of small controls such as chips. |
| `--kh-icon-size` | `18px` | The size of icons inside icon buttons. |
| `--kh-radius-small` | `4px` | Corners of chips, badges and small marks. |
| `--kh-radius-medium` | `6px` | Corners of buttons, inputs and tooltips. |
| `--kh-radius-large` | `10px` | Corners of panels and dialogs. |
| `--kh-radius-round` | `999px` | Fully round corners: switches, counters, dots. |
| `--kh-border-width` | `1px` | The width of hairlines and control borders. |
| `--kh-border-width-strong` | `2px` | The width of selected tabs and strong marks. |
| `--kh-layout-max-width` | `1280px` | The widest the page content grows. |
| `--kh-layout-gutter` | `16px` | The space at the left and right of the page. |
| `--kh-dialog-width` | `980px` | The width of a large dialog, such as the file preview. |
| `--kh-settings-nav-width` | `220px` | The width of the section list on the Settings page. |
| `--kh-settings-label-width` | `13rem` | The width of a setting's label, wide enough that labels stay on one line. |
| `--kh-table-max-height` | `70vh` | The tallest a table grows before it scrolls inside its own box, under a header that stays in view. |
| `--kh-dialog-height` | `680px` | The height of the settings dialog. |
| `--kh-dialog-width-small` | `640px` | The width of the project settings dialog. |

### Base: shadows, motion and focus

| Token | Default | Meaning |
| --- | --- | --- |
| `--kh-shadow-small` | `0 1px 2px rgba(24, 27, 31, 0.10), 0 1px 1px rgba(24, 27, 31, 0.04)` | A small shadow for raised controls on light surfaces. |
| `--kh-shadow-medium` | `0 1px 2px rgba(24, 27, 31, 0.06), 0 4px 14px rgba(24, 27, 31, 0.05)` | A soft shadow that lifts a panel off the light page. |
| `--kh-shadow-large` | `0 18px 44px rgba(24, 27, 31, 0.20), 0 3px 10px rgba(24, 27, 31, 0.10)` | A large shadow for dialogs and pop-ups on light surfaces. |
| `--kh-shadow-inset` | `inset 0 1px 2px rgba(24, 27, 31, 0.10)` | An inner shadow for wells and pressed controls on light surfaces. |
| `--kh-shadow-small-dark` | `0 1px 2px rgba(0, 0, 0, 0.45), inset 0 1px 0 rgba(255, 255, 255, 0.06)` | A small shadow for raised controls on dark surfaces, with a light upper edge. |
| `--kh-shadow-medium-dark` | `0 1px 2px rgba(0, 0, 0, 0.40), 0 6px 18px rgba(0, 0, 0, 0.28)` | A soft shadow that lifts a panel off the dark page. |
| `--kh-shadow-large-dark` | `0 20px 48px rgba(0, 0, 0, 0.65), 0 0 0 1px rgba(255, 255, 255, 0.06)` | A large shadow for dialogs on dark surfaces. |
| `--kh-shadow-inset-dark` | `inset 0 1px 3px rgba(0, 0, 0, 0.55)` | An inner shadow for wells and pressed controls on dark surfaces. |
| `--kh-shadow-none` | `none` | No shadow. |
| `--kh-scrim-light` | `rgba(24, 27, 31, 0.45)` | The dimming behind a dialog on light pages. |
| `--kh-scrim-dark` | `rgba(0, 0, 0, 0.6)` | The dimming behind a dialog on dark pages. |
| `--kh-duration-fast` | `120ms` | Quick changes such as hover. |
| `--kh-duration-normal` | `200ms` | Changes that show something opening. |
| `--kh-easing-standard` | `cubic-bezier(0.2, 0, 0, 1)` | The easing of every transition. |
| `--kh-focus-width` | `2px` | The width of the keyboard focus ring. |
| `--kh-focus-offset` | `2px` | The gap between an element and its focus ring. |

### Semantic: interaction for both modes

| Token | Default | Meaning |
| --- | --- | --- |
| `--kh-interaction-disabled-opacity` | `0.55` | How faded content that is done or cannot be used looks. |

### Semantic: type roles

| Token | Default | Meaning |
| --- | --- | --- |
| `--kh-type-page-title-family` | `var(--kh-font-display)` | Page titles: a project's name. Family. |
| `--kh-type-page-title-size` | `var(--kh-size-5)` | Page titles: a project's name. Size. |
| `--kh-type-page-title-weight` | `var(--kh-weight-bold)` | Page titles: a project's name. Weight. |
| `--kh-type-page-title-leading` | `var(--kh-leading-tight)` | Page titles: a project's name. Line height. |
| `--kh-type-page-title-tracking` | `var(--kh-tracking-tight)` | Page titles: a project's name. Letter spacing. |
| `--kh-type-page-title-case` | `none` | Page titles: a project's name. Letter case: none, uppercase or lowercase. |
| `--kh-type-section-title-family` | `var(--kh-font-display)` | Section titles on a page. Family. |
| `--kh-type-section-title-size` | `var(--kh-size-4)` | Section titles on a page. Size. |
| `--kh-type-section-title-weight` | `var(--kh-weight-bold)` | Section titles on a page. Weight. |
| `--kh-type-section-title-leading` | `var(--kh-leading-tight)` | Section titles on a page. Line height. |
| `--kh-type-section-title-tracking` | `var(--kh-tracking-normal)` | Section titles on a page. Letter spacing. |
| `--kh-type-section-title-case` | `none` | Section titles on a page. Letter case: none, uppercase or lowercase. |
| `--kh-type-subsection-title-family` | `var(--kh-font-display)` | Titles inside a section. Family. |
| `--kh-type-subsection-title-size` | `var(--kh-size-3)` | Titles inside a section. Size. |
| `--kh-type-subsection-title-weight` | `var(--kh-weight-bold)` | Titles inside a section. Weight. |
| `--kh-type-subsection-title-leading` | `var(--kh-leading-tight)` | Titles inside a section. Line height. |
| `--kh-type-subsection-title-tracking` | `var(--kh-tracking-normal)` | Titles inside a section. Letter spacing. |
| `--kh-type-subsection-title-case` | `none` | Titles inside a section. Letter case: none, uppercase or lowercase. |
| `--kh-type-label-family` | `var(--kh-font-text)` | Labels of controls and fields. Family. |
| `--kh-type-label-size` | `var(--kh-size-2)` | Labels of controls and fields. Size. |
| `--kh-type-label-weight` | `var(--kh-weight-bold)` | Labels of controls and fields. Weight. |
| `--kh-type-label-leading` | `var(--kh-leading-normal)` | Labels of controls and fields. Line height. |
| `--kh-type-label-tracking` | `var(--kh-tracking-normal)` | Labels of controls and fields. Letter spacing. |
| `--kh-type-label-case` | `none` | Labels of controls and fields. Letter case: none, uppercase or lowercase. |
| `--kh-type-control-family` | `var(--kh-font-text)` | Text inside controls: buttons, inputs, chips. Family. |
| `--kh-type-control-size` | `var(--kh-size-2)` | Text inside controls: buttons, inputs, chips. Size. |
| `--kh-type-control-weight` | `var(--kh-weight-medium)` | Text inside controls: buttons, inputs, chips. Weight. |
| `--kh-type-control-leading` | `var(--kh-leading-tight)` | Text inside controls: buttons, inputs, chips. Line height. |
| `--kh-type-control-tracking` | `var(--kh-tracking-normal)` | Text inside controls: buttons, inputs, chips. Letter spacing. |
| `--kh-type-control-case` | `none` | Text inside controls: buttons, inputs, chips. Letter case: none, uppercase or lowercase. |
| `--kh-type-body-family` | `var(--kh-font-text)` | Body text. Family. |
| `--kh-type-body-size` | `var(--kh-size-2)` | Body text. Size. |
| `--kh-type-body-weight` | `var(--kh-weight-regular)` | Body text. Weight. |
| `--kh-type-body-leading` | `var(--kh-leading-normal)` | Body text. Line height. |
| `--kh-type-body-tracking` | `var(--kh-tracking-normal)` | Body text. Letter spacing. |
| `--kh-type-body-case` | `none` | Body text. Letter case: none, uppercase or lowercase. |
| `--kh-type-small-family` | `var(--kh-font-text)` | Dense text: tables and lists. Family. |
| `--kh-type-small-size` | `var(--kh-size-2)` | Dense text: tables and lists. Size. |
| `--kh-type-small-weight` | `var(--kh-weight-regular)` | Dense text: tables and lists. Weight. |
| `--kh-type-small-leading` | `var(--kh-leading-normal)` | Dense text: tables and lists. Line height. |
| `--kh-type-small-tracking` | `var(--kh-tracking-normal)` | Dense text: tables and lists. Letter spacing. |
| `--kh-type-small-case` | `none` | Dense text: tables and lists. Letter case: none, uppercase or lowercase. |
| `--kh-type-reading-family` | `var(--kh-font-text)` | Long reading text: descriptions and research. Family. |
| `--kh-type-reading-size` | `var(--kh-size-3)` | Long reading text: descriptions and research. Size. |
| `--kh-type-reading-weight` | `var(--kh-weight-regular)` | Long reading text: descriptions and research. Weight. |
| `--kh-type-reading-leading` | `var(--kh-leading-loose)` | Long reading text: descriptions and research. Line height. |
| `--kh-type-reading-tracking` | `var(--kh-tracking-normal)` | Long reading text: descriptions and research. Letter spacing. |
| `--kh-type-reading-case` | `none` | Long reading text: descriptions and research. Letter case: none, uppercase or lowercase. |
| `--kh-type-meta-family` | `var(--kh-font-text)` | Meta text: dates, counts, help. Family. |
| `--kh-type-meta-size` | `var(--kh-size-2)` | Meta text: dates, counts, help. Size: the readable floor, quieter by colour rather than by size. |
| `--kh-type-micro-size` | `var(--kh-size-1)` | Micro labels: the number inside a badge or counter. Size. |
| `--kh-type-meta-weight` | `var(--kh-weight-regular)` | Meta text: dates, counts, help. Weight. |
| `--kh-type-meta-leading` | `var(--kh-leading-normal)` | Meta text: dates, counts, help. Line height. |
| `--kh-type-meta-tracking` | `var(--kh-tracking-normal)` | Meta text: dates, counts, help. Letter spacing. |
| `--kh-type-meta-case` | `none` | Meta text: dates, counts, help. Letter case: none, uppercase or lowercase. |
| `--kh-type-number-family` | `var(--kh-font-numbers)` | Large figures. Family. |
| `--kh-type-number-size` | `var(--kh-size-6)` | Large figures. Size. |
| `--kh-type-number-weight` | `var(--kh-weight-bold)` | Large figures. Weight. |
| `--kh-type-number-leading` | `var(--kh-leading-tight)` | Large figures. Line height. |
| `--kh-type-number-tracking` | `var(--kh-tracking-tight)` | Large figures. Letter spacing. |
| `--kh-type-number-case` | `none` | Large figures. Letter case: none, uppercase or lowercase. |
| `--kh-type-code-family` | `var(--kh-font-code)` | Code, paths and commands. Family. |
| `--kh-type-code-size` | `var(--kh-size-2)` | Code, paths and commands. Size. |
| `--kh-type-code-weight` | `var(--kh-weight-regular)` | Code, paths and commands. Weight. |
| `--kh-type-code-leading` | `var(--kh-leading-normal)` | Code, paths and commands. Line height. |
| `--kh-type-code-tracking` | `var(--kh-tracking-normal)` | Code, paths and commands. Letter spacing. |
| `--kh-type-code-case` | `none` | Code, paths and commands. Letter case: none, uppercase or lowercase. |

### Semantic: surfaces

| Token | Default | Meaning |
| --- | --- | --- |
| `--kh-surface-page` | light `var(--kh-color-neutral-100)`, dark `var(--kh-color-neutral-925)` | The page behind everything. |
| `--kh-surface-panel` | light `var(--kh-color-neutral-0)`, dark `var(--kh-color-neutral-900)` | A panel that groups content: the totals strip, the lists and tables, dialogs. |
| `--kh-surface-raised` | light `var(--kh-color-neutral-0)`, dark `var(--kh-color-neutral-850)` | A raised surface: buttons, inputs, the header. |
| `--kh-surface-sunken` | light `var(--kh-color-neutral-150)`, dark `var(--kh-color-neutral-950)` | A sunken surface: code, wells, the track of a segmented control. |
| `--kh-surface-overlay` | light `var(--kh-color-neutral-0)`, dark `var(--kh-color-neutral-900)` | Pop-ups and dialogs above the page. |
| `--kh-surface-scrim` | light `var(--kh-scrim-light)`, dark `var(--kh-scrim-dark)` | The dimming behind a dialog. |

### Semantic: text

| Token | Default | Meaning |
| --- | --- | --- |
| `--kh-text-primary` | light `var(--kh-color-neutral-900)`, dark `var(--kh-color-neutral-150)` | Main text. |
| `--kh-text-secondary` | light `var(--kh-color-neutral-700)`, dark `var(--kh-color-neutral-300)` | Supporting text that still needs reading. |
| `--kh-text-muted` | light `var(--kh-color-neutral-600)`, dark `var(--kh-color-neutral-400)` | Quiet text: dates, counts, help. |
| `--kh-text-inverse` | light `var(--kh-color-neutral-0)`, dark `var(--kh-color-neutral-925)` | Text on a strong fill, such as the inside of a dark node. |
| `--kh-text-link` | light `var(--kh-color-blue-600)`, dark `var(--kh-color-blue-300)` | Links. |
| `--kh-text-link-hover` | light `var(--kh-color-blue-800)`, dark `var(--kh-color-blue-200)` | Links under the pointer. |

### Semantic: borders

| Token | Default | Meaning |
| --- | --- | --- |
| `--kh-border-subtle` | light `var(--kh-color-neutral-200)`, dark `var(--kh-color-neutral-800)` | Hairlines between rows and around panels. |
| `--kh-border-default` | light `var(--kh-color-neutral-300)`, dark `var(--kh-color-neutral-750)` | Borders that group, such as table headings. |
| `--kh-border-control` | light `var(--kh-color-neutral-450)`, dark `var(--kh-color-neutral-550)` | The edge of a control. Holds 3 to 1 against its surface, so a control reads as one. |
| `--kh-border-strong` | light `var(--kh-color-neutral-600)`, dark `var(--kh-color-neutral-400)` | A strong edge: pressed and hovered controls. |

### Semantic: states

| Token | Default | Meaning |
| --- | --- | --- |
| `--kh-state-needs-you` | light `var(--kh-color-blue-600)`, dark `var(--kh-color-blue-300)` | Something waits for the user: open questions. |
| `--kh-state-needs-you-surface` | light `var(--kh-color-blue-50)`, dark `var(--kh-color-blue-950)` | A background that marks what waits for the user. |
| `--kh-state-good` | light `var(--kh-color-green-600)`, dark `var(--kh-color-green-300)` | Done, saved, connected. |
| `--kh-state-good-surface` | light `var(--kh-color-green-50)`, dark `var(--kh-color-green-950)` | A background for good news. |
| `--kh-state-warning` | light `var(--kh-color-amber-600)`, dark `var(--kh-color-amber-300)` | Blocked or changed: look at this. |
| `--kh-state-warning-surface` | light `var(--kh-color-amber-50)`, dark `var(--kh-color-amber-950)` | A background for warnings. |
| `--kh-attention` | light `var(--kh-color-yellow-400)`, dark `var(--kh-color-yellow-400)` | A count that asks to be looked at: the yellow notification circle. |
| `--kh-attention-text` | light `var(--kh-color-neutral-900)`, dark `var(--kh-color-neutral-950)` | Text on the attention colour. |
| `--kh-attention-surface` | light `var(--kh-color-amber-50)`, dark `var(--kh-color-amber-950)` | A quiet background for something new. |
| `--kh-attention-strong` | light `var(--kh-color-amber-600)`, dark `var(--kh-color-amber-300)` | Text and edges for something new on a quiet background. |
| `--kh-state-bad` | light `var(--kh-color-red-600)`, dark `var(--kh-color-red-300)` | Errors and failures. |
| `--kh-state-bad-surface` | light `var(--kh-color-red-50)`, dark `var(--kh-color-red-950)` | A background for errors. |
| `--kh-state-info` | light `var(--kh-color-blue-600)`, dark `var(--kh-color-blue-300)` | Neutral information. |
| `--kh-state-info-surface` | light `var(--kh-color-blue-50)`, dark `var(--kh-color-blue-950)` | A background for information. |

### Semantic: interaction

| Token | Default | Meaning |
| --- | --- | --- |
| `--kh-interaction-hover` | light `var(--kh-color-neutral-100)`, dark `var(--kh-color-neutral-825)` | The background of something under the pointer. |
| `--kh-interaction-pressed` | light `var(--kh-color-neutral-150)`, dark `var(--kh-color-neutral-800)` | The background while something is pressed. |
| `--kh-interaction-selected` | light `var(--kh-color-blue-50)`, dark `var(--kh-color-blue-900)` | The background of something chosen. |
| `--kh-interaction-selected-border` | light `var(--kh-color-blue-600)`, dark `var(--kh-color-blue-300)` | The edge of something chosen. |
| `--kh-interaction-selected-text` | light `var(--kh-color-blue-700)`, dark `var(--kh-color-blue-200)` | The text of something chosen. |
| `--kh-interaction-disabled` | light `var(--kh-color-neutral-100)`, dark `var(--kh-color-neutral-850)` | The background of a control that cannot be used now. |
| `--kh-interaction-disabled-text` | light `var(--kh-color-neutral-400)`, dark `var(--kh-color-neutral-550)` | The text of a control that cannot be used now. |

### Semantic: accent and focus

| Token | Default | Meaning |
| --- | --- | --- |
| `--kh-accent` | light `var(--kh-color-blue-600)`, dark `var(--kh-color-blue-550)` | The one colour that marks the main action and what is switched on. Settings, Appearance, Accent colour replaces it. |
| `--kh-accent-hover` | light `var(--kh-color-blue-700)`, dark `var(--kh-color-blue-500)` | The accent under the pointer. |
| `--kh-accent-pressed` | light `var(--kh-color-blue-800)`, dark `var(--kh-color-blue-600)` | The accent while pressed. |
| `--kh-accent-text` | light `var(--kh-color-neutral-0)`, dark `var(--kh-color-neutral-0)` | Text on the accent. |
| `--kh-accent-surface` | light `var(--kh-color-blue-50)`, dark `var(--kh-color-blue-950)` | A pale accent background. |
| `--kh-focus-color` | light `var(--kh-color-blue-600)`, dark `var(--kh-color-blue-300)` | The keyboard focus ring. |

### Semantic: elevation

| Token | Default | Meaning |
| --- | --- | --- |
| `--kh-elevation-raised` | light `var(--kh-shadow-small)`, dark `var(--kh-shadow-small-dark)` | The shadow under raised controls. |
| `--kh-elevation-panel` | light `var(--kh-shadow-medium)`, dark `var(--kh-shadow-medium-dark)` | The shadow under a panel. |
| `--kh-elevation-pressed` | light `var(--kh-shadow-inset)`, dark `var(--kh-shadow-inset-dark)` | The inner shadow of wells, inputs and pressed controls. |
| `--kh-elevation-overlay` | light `var(--kh-shadow-large)`, dark `var(--kh-shadow-large-dark)` | The shadow under dialogs and pop-ups. |

### Semantic: data colours

| Token | Default | Meaning |
| --- | --- | --- |
| `--kh-data-1` | light `var(--kh-color-blue-450)`, dark `var(--kh-color-blue-400)` | Chart colour 1, blue. |
| `--kh-data-2` | light `var(--kh-color-orange-400)`, dark `var(--kh-color-orange-500)` | Chart colour 2, orange. |
| `--kh-data-3` | light `var(--kh-color-aqua-400)`, dark `var(--kh-color-aqua-500)` | Chart colour 3, aqua. |
| `--kh-data-4` | light `var(--kh-color-yellow-400)`, dark `var(--kh-color-yellow-500)` | Chart colour 4, yellow. |
| `--kh-data-5` | light `var(--kh-color-magenta-300)`, dark `var(--kh-color-magenta-500)` | Chart colour 5, magenta. |
| `--kh-data-6` | light `var(--kh-color-green-550)`, dark `var(--kh-color-green-450)` | Chart colour 6, green. |
| `--kh-data-7` | light `var(--kh-color-violet-500)`, dark `var(--kh-color-violet-300)` | Chart colour 7, violet. |
| `--kh-data-8` | light `var(--kh-color-red-450)`, dark `var(--kh-color-red-400)` | Chart colour 8, red. |
| `--kh-data-neutral` | light `var(--kh-color-neutral-500)`, dark `var(--kh-color-neutral-400)` | A chart colour for other and unknown. |
| `--kh-data-track` | light `var(--kh-color-neutral-200)`, dark `var(--kh-color-neutral-800)` | The empty part of a bar. |

### Component: Header

| Token | Default | Meaning |
| --- | --- | --- |
| `--kh-header-bg` | `var(--kh-surface-raised)` | Header background at rest. |
| `--kh-header-text` | `var(--kh-text-primary)` | Header text at rest. |
| `--kh-header-border` | `var(--kh-border-subtle)` | Header border at rest. |
| `--kh-header-family` | `var(--kh-type-label-family)` | Header text: family. |
| `--kh-header-size` | `var(--kh-type-label-size)` | Header text: size. |
| `--kh-header-weight` | `var(--kh-type-label-weight)` | Header text: weight. |
| `--kh-header-leading` | `var(--kh-type-label-leading)` | Header text: line height. |
| `--kh-header-tracking` | `var(--kh-type-label-tracking)` | Header text: letter spacing. |
| `--kh-header-case` | `var(--kh-type-label-case)` | Header text: letter case. |
| `--kh-header-shadow` | `var(--kh-elevation-raised)` | The header's shadow. |
| `--kh-header-height` | `var(--kh-control-height)` | The least height of the header's row, plus its padding. |

### Component: Product name

| Token | Default | Meaning |
| --- | --- | --- |
| `--kh-product-name-text` | `var(--kh-text-primary)` | Product name text at rest. |
| `--kh-product-name-text-hover` | `var(--kh-text-link)` | Product name text under the pointer. |
| `--kh-product-name-family` | `var(--kh-type-subsection-title-family)` | Product name text: family. |
| `--kh-product-name-size` | `var(--kh-type-subsection-title-size)` | Product name text: size. |
| `--kh-product-name-weight` | `var(--kh-type-subsection-title-weight)` | Product name text: weight. |
| `--kh-product-name-leading` | `var(--kh-type-subsection-title-leading)` | Product name text: line height. |
| `--kh-product-name-tracking` | `var(--kh-type-subsection-title-tracking)` | Product name text: letter spacing. |
| `--kh-product-name-case` | `var(--kh-type-subsection-title-case)` | Product name text: letter case. |

### Component: Logo

| Token | Default | Meaning |
| --- | --- | --- |
| `--kh-logo-text` | `var(--kh-text-primary)` | Logo text at rest. |
| `--kh-logo-dot` | `var(--kh-accent)` | The colour of the logo's dot. |
| `--kh-logo-size` | `26px` | The height of the logo in the header. |
| `--kh-logo-motion` | `none` | The logo's animation: none, or kh-logo-pulse to let the dot breathe when the page may move. |

### Component: Page title

| Token | Default | Meaning |
| --- | --- | --- |
| `--kh-page-title-text` | `var(--kh-text-primary)` | Page title text at rest. |
| `--kh-page-title-family` | `var(--kh-type-page-title-family)` | Page title text: family. |
| `--kh-page-title-size` | `var(--kh-type-page-title-size)` | Page title text: size. |
| `--kh-page-title-weight` | `var(--kh-type-page-title-weight)` | Page title text: weight. |
| `--kh-page-title-leading` | `var(--kh-type-page-title-leading)` | Page title text: line height. |
| `--kh-page-title-tracking` | `var(--kh-type-page-title-tracking)` | Page title text: letter spacing. |
| `--kh-page-title-case` | `var(--kh-type-page-title-case)` | Page title text: letter case. |

### Component: Section title

| Token | Default | Meaning |
| --- | --- | --- |
| `--kh-section-title-text` | `var(--kh-text-primary)` | Section title text at rest. |
| `--kh-section-title-family` | `var(--kh-type-section-title-family)` | Section title text: family. |
| `--kh-section-title-size` | `var(--kh-type-section-title-size)` | Section title text: size. |
| `--kh-section-title-weight` | `var(--kh-type-section-title-weight)` | Section title text: weight. |
| `--kh-section-title-leading` | `var(--kh-type-section-title-leading)` | Section title text: line height. |
| `--kh-section-title-tracking` | `var(--kh-type-section-title-tracking)` | Section title text: letter spacing. |
| `--kh-section-title-case` | `var(--kh-type-section-title-case)` | Section title text: letter case. |

### Component: Subsection title

| Token | Default | Meaning |
| --- | --- | --- |
| `--kh-subsection-title-text` | `var(--kh-text-primary)` | Subsection title text at rest. |
| `--kh-subsection-title-family` | `var(--kh-type-subsection-title-family)` | Subsection title text: family. |
| `--kh-subsection-title-size` | `var(--kh-type-subsection-title-size)` | Subsection title text: size. |
| `--kh-subsection-title-weight` | `var(--kh-type-subsection-title-weight)` | Subsection title text: weight. |
| `--kh-subsection-title-leading` | `var(--kh-type-subsection-title-leading)` | Subsection title text: line height. |
| `--kh-subsection-title-tracking` | `var(--kh-type-subsection-title-tracking)` | Subsection title text: letter spacing. |
| `--kh-subsection-title-case` | `var(--kh-type-subsection-title-case)` | Subsection title text: letter case. |

### Component: Body text

| Token | Default | Meaning |
| --- | --- | --- |
| `--kh-body-text` | `var(--kh-text-primary)` | Body text text at rest. |
| `--kh-body-bg` | `var(--kh-surface-page)` | Body text background at rest. |
| `--kh-body-family` | `var(--kh-type-body-family)` | Body text text: family. |
| `--kh-body-size` | `var(--kh-type-body-size)` | Body text text: size. |
| `--kh-body-weight` | `var(--kh-type-body-weight)` | Body text text: weight. |
| `--kh-body-leading` | `var(--kh-type-body-leading)` | Body text text: line height. |
| `--kh-body-tracking` | `var(--kh-type-body-tracking)` | Body text text: letter spacing. |
| `--kh-body-case` | `var(--kh-type-body-case)` | Body text text: letter case. |

### Component: Reading text

| Token | Default | Meaning |
| --- | --- | --- |
| `--kh-reading-text` | `var(--kh-text-primary)` | Reading text text at rest. |
| `--kh-reading-family` | `var(--kh-type-reading-family)` | Reading text text: family. |
| `--kh-reading-size` | `var(--kh-type-reading-size)` | Reading text text: size. |
| `--kh-reading-weight` | `var(--kh-type-reading-weight)` | Reading text text: weight. |
| `--kh-reading-leading` | `var(--kh-type-reading-leading)` | Reading text text: line height. |
| `--kh-reading-tracking` | `var(--kh-type-reading-tracking)` | Reading text text: letter spacing. |
| `--kh-reading-case` | `var(--kh-type-reading-case)` | Reading text text: letter case. |

### Component: Meta text

| Token | Default | Meaning |
| --- | --- | --- |
| `--kh-meta-text` | `var(--kh-text-muted)` | Meta text text at rest. |
| `--kh-meta-family` | `var(--kh-type-meta-family)` | Meta text text: family. |
| `--kh-meta-size` | `var(--kh-type-meta-size)` | Meta text text: size. |
| `--kh-meta-weight` | `var(--kh-type-meta-weight)` | Meta text text: weight. |
| `--kh-meta-leading` | `var(--kh-type-meta-leading)` | Meta text text: line height. |
| `--kh-meta-tracking` | `var(--kh-type-meta-tracking)` | Meta text text: letter spacing. |
| `--kh-meta-case` | `var(--kh-type-meta-case)` | Meta text text: letter case. |

### Component: Label

| Token | Default | Meaning |
| --- | --- | --- |
| `--kh-label-text` | `var(--kh-text-secondary)` | Label text at rest. |
| `--kh-label-family` | `var(--kh-type-label-family)` | Label text: family. |
| `--kh-label-size` | `var(--kh-type-label-size)` | Label text: size. |
| `--kh-label-weight` | `var(--kh-type-label-weight)` | Label text: weight. |
| `--kh-label-leading` | `var(--kh-type-label-leading)` | Label text: line height. |
| `--kh-label-tracking` | `var(--kh-type-label-tracking)` | Label text: letter spacing. |
| `--kh-label-case` | `var(--kh-type-label-case)` | Label text: letter case. |

### Component: Help text

| Token | Default | Meaning |
| --- | --- | --- |
| `--kh-help-text` | `var(--kh-text-muted)` | Help text text at rest. |
| `--kh-help-family` | `var(--kh-type-meta-family)` | Help text text: family. |
| `--kh-help-size` | `var(--kh-type-meta-size)` | Help text text: size. |
| `--kh-help-weight` | `var(--kh-type-meta-weight)` | Help text text: weight. |
| `--kh-help-leading` | `var(--kh-type-meta-leading)` | Help text text: line height. |
| `--kh-help-tracking` | `var(--kh-type-meta-tracking)` | Help text text: letter spacing. |
| `--kh-help-case` | `var(--kh-type-meta-case)` | Help text text: letter case. |

### Component: Link

| Token | Default | Meaning |
| --- | --- | --- |
| `--kh-link-text` | `var(--kh-text-link)` | Link text at rest. |
| `--kh-link-text-hover` | `var(--kh-text-link-hover)` | Link text under the pointer. |
| `--kh-link-text-pressed` | `var(--kh-text-link-hover)` | Link text while pressed. |
| `--kh-link-text-focus` | `var(--kh-text-link)` | Link text with keyboard focus. |
| `--kh-link-text-visited` | `var(--kh-text-link)` | Link text after it was followed. |
| `--kh-link-underline` | `transparent` | Link underline at rest. Links in reading text are always underlined. |
| `--kh-link-underline-hover` | `var(--kh-text-link-hover)` | Link underline under the pointer. |

### Component: Quiet link

| Token | Default | Meaning |
| --- | --- | --- |
| `--kh-link-quiet-text` | `var(--kh-text-primary)` | Quiet link text at rest. |
| `--kh-link-quiet-text-hover` | `var(--kh-text-link)` | Quiet link text under the pointer. |
| `--kh-link-quiet-underline` | `var(--kh-border-default)` | Quiet link underline at rest. |
| `--kh-link-quiet-underline-hover` | `var(--kh-text-link)` | Quiet link underline under the pointer. |

### Component: Primary button

| Token | Default | Meaning |
| --- | --- | --- |
| `--kh-button-primary-bg` | `var(--kh-accent)` | Primary button background at rest. |
| `--kh-button-primary-bg-hover` | `var(--kh-accent-hover)` | Primary button background under the pointer. |
| `--kh-button-primary-bg-pressed` | `var(--kh-accent-pressed)` | Primary button background while pressed. |
| `--kh-button-primary-bg-focus` | `var(--kh-accent)` | Primary button background with keyboard focus. |
| `--kh-button-primary-bg-disabled` | `var(--kh-interaction-disabled)` | Primary button background when it cannot be used. |
| `--kh-button-primary-text` | `var(--kh-accent-text)` | Primary button text at rest. |
| `--kh-button-primary-text-hover` | `var(--kh-accent-text)` | Primary button text under the pointer. |
| `--kh-button-primary-text-pressed` | `var(--kh-accent-text)` | Primary button text while pressed. |
| `--kh-button-primary-text-focus` | `var(--kh-accent-text)` | Primary button text with keyboard focus. |
| `--kh-button-primary-text-disabled` | `var(--kh-interaction-disabled-text)` | Primary button text when it cannot be used. |
| `--kh-button-primary-border` | `var(--kh-accent)` | Primary button border at rest. |
| `--kh-button-primary-border-hover` | `var(--kh-accent-hover)` | Primary button border under the pointer. |
| `--kh-button-primary-border-pressed` | `var(--kh-accent-pressed)` | Primary button border while pressed. |
| `--kh-button-primary-border-focus` | `var(--kh-accent)` | Primary button border with keyboard focus. |
| `--kh-button-primary-border-disabled` | `var(--kh-interaction-disabled)` | Primary button border when it cannot be used. |
| `--kh-button-primary-family` | `var(--kh-type-control-family)` | Primary button text: family. |
| `--kh-button-primary-size` | `var(--kh-type-control-size)` | Primary button text: size. |
| `--kh-button-primary-weight` | `var(--kh-type-label-weight)` | Primary button text: weight. |
| `--kh-button-primary-leading` | `var(--kh-type-control-leading)` | Primary button text: line height. |
| `--kh-button-primary-tracking` | `var(--kh-type-control-tracking)` | Primary button text: letter spacing. |
| `--kh-button-primary-case` | `var(--kh-type-control-case)` | Primary button text: letter case. |
| `--kh-button-primary-shadow` | `var(--kh-elevation-raised)` | The primary button's shadow. |

### Component: Secondary button

| Token | Default | Meaning |
| --- | --- | --- |
| `--kh-button-secondary-bg` | `var(--kh-surface-raised)` | Secondary button background at rest. |
| `--kh-button-secondary-bg-hover` | `var(--kh-interaction-hover)` | Secondary button background under the pointer. |
| `--kh-button-secondary-bg-pressed` | `var(--kh-interaction-pressed)` | Secondary button background while pressed. |
| `--kh-button-secondary-bg-focus` | `var(--kh-surface-raised)` | Secondary button background with keyboard focus. |
| `--kh-button-secondary-bg-selected` | `var(--kh-interaction-selected)` | Secondary button background when chosen or on. |
| `--kh-button-secondary-bg-disabled` | `var(--kh-interaction-disabled)` | Secondary button background when it cannot be used. |
| `--kh-button-secondary-text` | `var(--kh-text-primary)` | Secondary button text at rest. |
| `--kh-button-secondary-text-hover` | `var(--kh-text-primary)` | Secondary button text under the pointer. |
| `--kh-button-secondary-text-pressed` | `var(--kh-text-primary)` | Secondary button text while pressed. |
| `--kh-button-secondary-text-focus` | `var(--kh-text-primary)` | Secondary button text with keyboard focus. |
| `--kh-button-secondary-text-selected` | `var(--kh-text-primary)` | Secondary button text when chosen or on. |
| `--kh-button-secondary-text-disabled` | `var(--kh-interaction-disabled-text)` | Secondary button text when it cannot be used. |
| `--kh-button-secondary-border` | `var(--kh-border-control)` | Secondary button border at rest. |
| `--kh-button-secondary-border-hover` | `var(--kh-border-strong)` | Secondary button border under the pointer. |
| `--kh-button-secondary-border-pressed` | `var(--kh-border-strong)` | Secondary button border while pressed. |
| `--kh-button-secondary-border-focus` | `var(--kh-border-control)` | Secondary button border with keyboard focus. |
| `--kh-button-secondary-border-selected` | `var(--kh-interaction-selected-border)` | Secondary button border when chosen or on. |
| `--kh-button-secondary-border-disabled` | `var(--kh-border-subtle)` | Secondary button border when it cannot be used. |
| `--kh-button-secondary-family` | `var(--kh-type-control-family)` | Secondary button text: family. |
| `--kh-button-secondary-size` | `var(--kh-type-control-size)` | Secondary button text: size. |
| `--kh-button-secondary-weight` | `var(--kh-type-control-weight)` | Secondary button text: weight. |
| `--kh-button-secondary-leading` | `var(--kh-type-control-leading)` | Secondary button text: line height. |
| `--kh-button-secondary-tracking` | `var(--kh-type-control-tracking)` | Secondary button text: letter spacing. |
| `--kh-button-secondary-case` | `var(--kh-type-control-case)` | Secondary button text: letter case. |
| `--kh-button-secondary-shadow` | `var(--kh-elevation-raised)` | The secondary button's shadow. |

### Component: Ghost button

| Token | Default | Meaning |
| --- | --- | --- |
| `--kh-button-ghost-bg` | `transparent` | Ghost button background at rest. |
| `--kh-button-ghost-bg-hover` | `var(--kh-interaction-hover)` | Ghost button background under the pointer. |
| `--kh-button-ghost-bg-pressed` | `var(--kh-interaction-pressed)` | Ghost button background while pressed. |
| `--kh-button-ghost-bg-focus` | `transparent` | Ghost button background with keyboard focus. |
| `--kh-button-ghost-bg-selected` | `var(--kh-interaction-selected)` | Ghost button background when chosen or on. |
| `--kh-button-ghost-bg-disabled` | `transparent` | Ghost button background when it cannot be used. |
| `--kh-button-ghost-text` | `var(--kh-text-link)` | Ghost button text at rest. |
| `--kh-button-ghost-text-hover` | `var(--kh-text-link-hover)` | Ghost button text under the pointer. |
| `--kh-button-ghost-text-pressed` | `var(--kh-text-link-hover)` | Ghost button text while pressed. |
| `--kh-button-ghost-text-focus` | `var(--kh-text-link)` | Ghost button text with keyboard focus. |
| `--kh-button-ghost-text-selected` | `var(--kh-interaction-selected-text)` | Ghost button text when chosen or on. |
| `--kh-button-ghost-text-disabled` | `var(--kh-interaction-disabled-text)` | Ghost button text when it cannot be used. |
| `--kh-button-ghost-family` | `var(--kh-type-control-family)` | Ghost button text: family. |
| `--kh-button-ghost-size` | `var(--kh-type-control-size)` | Ghost button text: size. |
| `--kh-button-ghost-weight` | `var(--kh-type-label-weight)` | Ghost button text: weight. |
| `--kh-button-ghost-leading` | `var(--kh-type-control-leading)` | Ghost button text: line height. |
| `--kh-button-ghost-tracking` | `var(--kh-type-control-tracking)` | Ghost button text: letter spacing. |
| `--kh-button-ghost-case` | `var(--kh-type-control-case)` | Ghost button text: letter case. |

### Component: Danger button

| Token | Default | Meaning |
| --- | --- | --- |
| `--kh-button-danger-bg` | `var(--kh-surface-raised)` | Danger button background at rest. |
| `--kh-button-danger-bg-hover` | `var(--kh-state-bad-surface)` | Danger button background under the pointer. |
| `--kh-button-danger-bg-pressed` | `var(--kh-state-bad-surface)` | Danger button background while pressed. |
| `--kh-button-danger-bg-focus` | `var(--kh-surface-raised)` | Danger button background with keyboard focus. |
| `--kh-button-danger-bg-disabled` | `var(--kh-interaction-disabled)` | Danger button background when it cannot be used. |
| `--kh-button-danger-text` | `var(--kh-state-bad)` | Danger button text at rest. |
| `--kh-button-danger-text-hover` | `var(--kh-state-bad)` | Danger button text under the pointer. |
| `--kh-button-danger-text-pressed` | `var(--kh-state-bad)` | Danger button text while pressed. |
| `--kh-button-danger-text-focus` | `var(--kh-state-bad)` | Danger button text with keyboard focus. |
| `--kh-button-danger-text-disabled` | `var(--kh-interaction-disabled-text)` | Danger button text when it cannot be used. |
| `--kh-button-danger-border` | `var(--kh-state-bad)` | Danger button border at rest. |
| `--kh-button-danger-border-hover` | `var(--kh-state-bad)` | Danger button border under the pointer. |
| `--kh-button-danger-border-pressed` | `var(--kh-state-bad)` | Danger button border while pressed. |
| `--kh-button-danger-border-focus` | `var(--kh-state-bad)` | Danger button border with keyboard focus. |
| `--kh-button-danger-border-disabled` | `var(--kh-border-subtle)` | Danger button border when it cannot be used. |
| `--kh-button-danger-family` | `var(--kh-type-control-family)` | Danger button text: family. |
| `--kh-button-danger-size` | `var(--kh-type-control-size)` | Danger button text: size. |
| `--kh-button-danger-weight` | `var(--kh-type-control-weight)` | Danger button text: weight. |
| `--kh-button-danger-leading` | `var(--kh-type-control-leading)` | Danger button text: line height. |
| `--kh-button-danger-tracking` | `var(--kh-type-control-tracking)` | Danger button text: letter spacing. |
| `--kh-button-danger-case` | `var(--kh-type-control-case)` | Danger button text: letter case. |

### Component: Button

| Token | Default | Meaning |
| --- | --- | --- |
| `--kh-button-height` | `var(--kh-control-height)` | The height of every button. |
| `--kh-button-padding-x` | `var(--kh-space-5)` | The space at a button's left and right. |
| `--kh-button-radius` | `var(--kh-radius-medium)` | The corners of every button. |
| `--kh-button-border-width` | `var(--kh-border-width)` | The border of every button. |
| `--kh-button-shadow-pressed` | `var(--kh-elevation-pressed)` | The inner shadow of a button while it is pressed. |

### Component: Icon button

| Token | Default | Meaning |
| --- | --- | --- |
| `--kh-icon-button-bg` | `var(--kh-surface-raised)` | Icon button background at rest. |
| `--kh-icon-button-bg-hover` | `var(--kh-interaction-hover)` | Icon button background under the pointer. |
| `--kh-icon-button-bg-pressed` | `var(--kh-interaction-pressed)` | Icon button background while pressed. |
| `--kh-icon-button-bg-focus` | `var(--kh-surface-raised)` | Icon button background with keyboard focus. |
| `--kh-icon-button-bg-selected` | `var(--kh-interaction-selected)` | Icon button background when chosen or on. |
| `--kh-icon-button-bg-disabled` | `var(--kh-interaction-disabled)` | Icon button background when it cannot be used. |
| `--kh-icon-button-text` | `var(--kh-text-secondary)` | Icon button text at rest. |
| `--kh-icon-button-text-hover` | `var(--kh-text-primary)` | Icon button text under the pointer. |
| `--kh-icon-button-text-pressed` | `var(--kh-text-primary)` | Icon button text while pressed. |
| `--kh-icon-button-text-focus` | `var(--kh-text-primary)` | Icon button text with keyboard focus. |
| `--kh-icon-button-text-selected` | `var(--kh-text-primary)` | Icon button text when chosen or on. |
| `--kh-icon-button-text-disabled` | `var(--kh-interaction-disabled-text)` | Icon button text when it cannot be used. |
| `--kh-icon-button-border` | `var(--kh-border-control)` | Icon button border at rest. |
| `--kh-icon-button-border-hover` | `var(--kh-border-strong)` | Icon button border under the pointer. |
| `--kh-icon-button-border-pressed` | `var(--kh-border-strong)` | Icon button border while pressed. |
| `--kh-icon-button-border-focus` | `var(--kh-border-control)` | Icon button border with keyboard focus. |
| `--kh-icon-button-border-selected` | `var(--kh-interaction-selected-border)` | Icon button border when chosen or on. |
| `--kh-icon-button-border-disabled` | `var(--kh-border-subtle)` | Icon button border when it cannot be used. |
| `--kh-icon-button-shadow` | `var(--kh-elevation-raised)` | The icon button's shadow. |
| `--kh-icon-button-size` | `var(--kh-control-height)` | The width and height of an icon button. |
| `--kh-icon-button-icon` | `var(--kh-icon-size)` | The size of the icon inside. |
| `--kh-icon-button-radius` | `var(--kh-radius-medium)` | The corners of an icon button. |

### Component: Switch

| Token | Default | Meaning |
| --- | --- | --- |
| `--kh-switch-track` | `var(--kh-border-control)` | Switch track at rest. |
| `--kh-switch-track-hover` | `var(--kh-border-strong)` | Switch track under the pointer. |
| `--kh-switch-track-focus` | `var(--kh-border-control)` | Switch track with keyboard focus. |
| `--kh-switch-track-selected` | `var(--kh-accent)` | Switch track when chosen or on. |
| `--kh-switch-track-disabled` | `var(--kh-interaction-disabled-text)` | Switch track when it cannot be used. |
| `--kh-switch-thumb` | `var(--kh-accent-text)` | Switch knob at rest. |
| `--kh-switch-thumb-hover` | `var(--kh-accent-text)` | Switch knob under the pointer. |
| `--kh-switch-thumb-focus` | `var(--kh-accent-text)` | Switch knob with keyboard focus. |
| `--kh-switch-thumb-selected` | `var(--kh-accent-text)` | Switch knob when chosen or on. |
| `--kh-switch-thumb-disabled` | `var(--kh-surface-raised)` | Switch knob when it cannot be used. |
| `--kh-switch-border` | `var(--kh-border-control)` | Switch border at rest. |
| `--kh-switch-border-hover` | `var(--kh-border-strong)` | Switch border under the pointer. |
| `--kh-switch-border-focus` | `var(--kh-border-control)` | Switch border with keyboard focus. |
| `--kh-switch-border-selected` | `var(--kh-accent)` | Switch border when chosen or on. |
| `--kh-switch-border-disabled` | `var(--kh-interaction-disabled-text)` | Switch border when it cannot be used. |
| `--kh-switch-family` | `var(--kh-type-control-family)` | Switch text: family. |
| `--kh-switch-size` | `var(--kh-type-control-size)` | Switch text: size. |
| `--kh-switch-weight` | `var(--kh-type-control-weight)` | Switch text: weight. |
| `--kh-switch-leading` | `var(--kh-type-control-leading)` | Switch text: line height. |
| `--kh-switch-tracking` | `var(--kh-type-control-tracking)` | Switch text: letter spacing. |
| `--kh-switch-case` | `var(--kh-type-control-case)` | Switch text: letter case. |
| `--kh-switch-width` | `36px` | The width of a switch. |
| `--kh-switch-height` | `20px` | The height of a switch. |

### Component: Checkbox

| Token | Default | Meaning |
| --- | --- | --- |
| `--kh-checkbox-bg` | `var(--kh-surface-raised)` | Checkbox background at rest. |
| `--kh-checkbox-bg-hover` | `var(--kh-interaction-hover)` | Checkbox background under the pointer. |
| `--kh-checkbox-bg-focus` | `var(--kh-surface-raised)` | Checkbox background with keyboard focus. |
| `--kh-checkbox-bg-selected` | `var(--kh-accent)` | Checkbox background when chosen or on. |
| `--kh-checkbox-bg-disabled` | `var(--kh-interaction-disabled)` | Checkbox background when it cannot be used. |
| `--kh-checkbox-border` | `var(--kh-border-control)` | Checkbox border at rest. |
| `--kh-checkbox-border-hover` | `var(--kh-border-strong)` | Checkbox border under the pointer. |
| `--kh-checkbox-border-focus` | `var(--kh-border-control)` | Checkbox border with keyboard focus. |
| `--kh-checkbox-border-selected` | `var(--kh-accent)` | Checkbox border when chosen or on. |
| `--kh-checkbox-border-disabled` | `var(--kh-border-subtle)` | Checkbox border when it cannot be used. |
| `--kh-checkbox-mark-selected` | `var(--kh-accent-text)` | Checkbox check mark when chosen or on. |
| `--kh-checkbox-mark-disabled` | `var(--kh-interaction-disabled-text)` | Checkbox check mark when it cannot be used. |
| `--kh-checkbox-family` | `var(--kh-type-control-family)` | Checkbox text: family. |
| `--kh-checkbox-size` | `var(--kh-type-control-size)` | Checkbox text: size. |
| `--kh-checkbox-weight` | `var(--kh-type-control-weight)` | Checkbox text: weight. |
| `--kh-checkbox-leading` | `var(--kh-type-control-leading)` | Checkbox text: line height. |
| `--kh-checkbox-tracking` | `var(--kh-type-control-tracking)` | Checkbox text: letter spacing. |
| `--kh-checkbox-case` | `var(--kh-type-control-case)` | Checkbox text: letter case. |
| `--kh-checkbox-box-size` | `16px` | The size of a checkbox. |
| `--kh-checkbox-radius` | `var(--kh-radius-small)` | The corners of a checkbox. |

### Component: Radio button

| Token | Default | Meaning |
| --- | --- | --- |
| `--kh-radio-bg` | `var(--kh-surface-raised)` | Radio button background at rest. |
| `--kh-radio-bg-hover` | `var(--kh-interaction-hover)` | Radio button background under the pointer. |
| `--kh-radio-bg-focus` | `var(--kh-surface-raised)` | Radio button background with keyboard focus. |
| `--kh-radio-bg-selected` | `var(--kh-surface-raised)` | Radio button background when chosen or on. |
| `--kh-radio-bg-disabled` | `var(--kh-interaction-disabled)` | Radio button background when it cannot be used. |
| `--kh-radio-border` | `var(--kh-border-control)` | Radio button border at rest. |
| `--kh-radio-border-hover` | `var(--kh-border-strong)` | Radio button border under the pointer. |
| `--kh-radio-border-focus` | `var(--kh-border-control)` | Radio button border with keyboard focus. |
| `--kh-radio-border-selected` | `var(--kh-accent)` | Radio button border when chosen or on. |
| `--kh-radio-border-disabled` | `var(--kh-border-subtle)` | Radio button border when it cannot be used. |
| `--kh-radio-mark-selected` | `var(--kh-accent)` | Radio button check mark when chosen or on. |
| `--kh-radio-mark-disabled` | `var(--kh-interaction-disabled-text)` | Radio button check mark when it cannot be used. |
| `--kh-radio-family` | `var(--kh-type-control-family)` | Radio button text: family. |
| `--kh-radio-size` | `var(--kh-type-control-size)` | Radio button text: size. |
| `--kh-radio-weight` | `var(--kh-type-control-weight)` | Radio button text: weight. |
| `--kh-radio-leading` | `var(--kh-type-control-leading)` | Radio button text: line height. |
| `--kh-radio-tracking` | `var(--kh-type-control-tracking)` | Radio button text: letter spacing. |
| `--kh-radio-case` | `var(--kh-type-control-case)` | Radio button text: letter case. |
| `--kh-radio-box-size` | `16px` | The size of a radio button. |

### Component: Segmented control

| Token | Default | Meaning |
| --- | --- | --- |
| `--kh-segmented-bg` | `transparent` | Segmented control background at rest. |
| `--kh-segmented-bg-hover` | `var(--kh-interaction-hover)` | Segmented control background under the pointer. |
| `--kh-segmented-bg-pressed` | `var(--kh-interaction-pressed)` | Segmented control background while pressed. |
| `--kh-segmented-bg-focus` | `transparent` | Segmented control background with keyboard focus. |
| `--kh-segmented-bg-selected` | `var(--kh-surface-raised)` | Segmented control background when chosen or on. |
| `--kh-segmented-bg-disabled` | `transparent` | Segmented control background when it cannot be used. |
| `--kh-segmented-text` | `var(--kh-text-secondary)` | Segmented control text at rest. |
| `--kh-segmented-text-hover` | `var(--kh-text-primary)` | Segmented control text under the pointer. |
| `--kh-segmented-text-pressed` | `var(--kh-text-primary)` | Segmented control text while pressed. |
| `--kh-segmented-text-focus` | `var(--kh-text-primary)` | Segmented control text with keyboard focus. |
| `--kh-segmented-text-selected` | `var(--kh-text-primary)` | Segmented control text when chosen or on. |
| `--kh-segmented-text-disabled` | `var(--kh-interaction-disabled-text)` | Segmented control text when it cannot be used. |
| `--kh-segmented-border` | `transparent` | Segmented control border at rest. |
| `--kh-segmented-border-hover` | `transparent` | Segmented control border under the pointer. |
| `--kh-segmented-border-pressed` | `transparent` | Segmented control border while pressed. |
| `--kh-segmented-border-focus` | `transparent` | Segmented control border with keyboard focus. |
| `--kh-segmented-border-selected` | `var(--kh-border-default)` | Segmented control border when chosen or on. |
| `--kh-segmented-border-disabled` | `transparent` | Segmented control border when it cannot be used. |
| `--kh-segmented-family` | `var(--kh-type-control-family)` | Segmented control text: family. |
| `--kh-segmented-size` | `var(--kh-type-control-size)` | Segmented control text: size. |
| `--kh-segmented-weight` | `var(--kh-type-control-weight)` | Segmented control text: weight. |
| `--kh-segmented-leading` | `var(--kh-type-control-leading)` | Segmented control text: line height. |
| `--kh-segmented-tracking` | `var(--kh-type-control-tracking)` | Segmented control text: letter spacing. |
| `--kh-segmented-case` | `var(--kh-type-control-case)` | Segmented control text: letter case. |
| `--kh-segmented-track` | `var(--kh-surface-sunken)` | The well that holds the choices of a segmented control. |
| `--kh-segmented-track-border` | `var(--kh-border-default)` | The edge of that well. |
| `--kh-segmented-shadow-selected` | `var(--kh-elevation-raised)` | The shadow under the chosen choice, which sits raised in the well. |
| `--kh-segmented-height` | `calc(var(--kh-control-height) - 6px)` | The height of one choice; with the well around it, the control height. |
| `--kh-segmented-radius` | `var(--kh-radius-medium)` | The corners of the well. |

### Component: Text input

| Token | Default | Meaning |
| --- | --- | --- |
| `--kh-input-bg` | `var(--kh-surface-raised)` | Text input background at rest. |
| `--kh-input-bg-hover` | `var(--kh-surface-raised)` | Text input background under the pointer. |
| `--kh-input-bg-focus` | `var(--kh-surface-raised)` | Text input background with keyboard focus. |
| `--kh-input-bg-disabled` | `var(--kh-interaction-disabled)` | Text input background when it cannot be used. |
| `--kh-input-text` | `var(--kh-text-primary)` | Text input text at rest. |
| `--kh-input-text-disabled` | `var(--kh-interaction-disabled-text)` | Text input text when it cannot be used. |
| `--kh-input-border` | `var(--kh-border-control)` | Text input border at rest. |
| `--kh-input-border-hover` | `var(--kh-border-strong)` | Text input border under the pointer. |
| `--kh-input-border-focus` | `var(--kh-focus-color)` | Text input border with keyboard focus. |
| `--kh-input-border-disabled` | `var(--kh-border-subtle)` | Text input border when it cannot be used. |
| `--kh-input-border-invalid` | `var(--kh-state-bad)` | Text input border when its value is wrong. |
| `--kh-input-placeholder` | `var(--kh-text-muted)` | Text input placeholder text at rest. |
| `--kh-input-family` | `var(--kh-type-control-family)` | Text input text: family. |
| `--kh-input-size` | `var(--kh-type-control-size)` | Text input text: size. |
| `--kh-input-weight` | `var(--kh-type-body-weight)` | Text input text: weight. |
| `--kh-input-leading` | `var(--kh-type-control-leading)` | Text input text: line height. |
| `--kh-input-tracking` | `var(--kh-type-control-tracking)` | Text input text: letter spacing. |
| `--kh-input-case` | `var(--kh-type-control-case)` | Text input text: letter case. |
| `--kh-input-height` | `var(--kh-control-height)` | The height of a one-line input. |
| `--kh-input-radius` | `var(--kh-radius-medium)` | The corners of inputs. |
| `--kh-input-padding-x` | `var(--kh-space-4)` | The space at an input's left and right. |
| `--kh-input-shadow` | `var(--kh-elevation-pressed)` | The inner shadow that makes an input read as a field to type in. |

### Component: Text area

| Token | Default | Meaning |
| --- | --- | --- |
| `--kh-textarea-bg` | `var(--kh-input-bg)` | Text area background at rest. |
| `--kh-textarea-text` | `var(--kh-input-text)` | Text area text at rest. |
| `--kh-textarea-border` | `var(--kh-input-border)` | Text area border at rest. |
| `--kh-textarea-border-focus` | `var(--kh-input-border-focus)` | Text area border with keyboard focus. |
| `--kh-textarea-family` | `var(--kh-type-body-family)` | Text area text: family. |
| `--kh-textarea-size` | `var(--kh-type-body-size)` | Text area text: size. |
| `--kh-textarea-weight` | `var(--kh-type-body-weight)` | Text area text: weight. |
| `--kh-textarea-leading` | `var(--kh-type-body-leading)` | Text area text: line height. |
| `--kh-textarea-tracking` | `var(--kh-type-body-tracking)` | Text area text: letter spacing. |
| `--kh-textarea-case` | `var(--kh-type-body-case)` | Text area text: letter case. |
| `--kh-textarea-min-height` | `120px` | The least height of a text area. |

### Component: Number input

| Token | Default | Meaning |
| --- | --- | --- |
| `--kh-number-input-bg` | `var(--kh-input-bg)` | Number input background at rest. |
| `--kh-number-input-text` | `var(--kh-input-text)` | Number input text at rest. |
| `--kh-number-input-border` | `var(--kh-input-border)` | Number input border at rest. |
| `--kh-number-input-border-focus` | `var(--kh-input-border-focus)` | Number input border with keyboard focus. |
| `--kh-number-input-border-selected` | `var(--kh-interaction-selected-border)` | Number input border when chosen or on. |
| `--kh-number-input-bg-selected` | `var(--kh-interaction-selected)` | Number input background when its number is the one in use. |
| `--kh-number-input-width` | `5.5em` | The width of a number box, such as the days box of the time window. |
| `--kh-number-input-figures` | `var(--kh-figures-tabular)` | The figures inside a number box. |

### Component: Select

| Token | Default | Meaning |
| --- | --- | --- |
| `--kh-select-bg` | `var(--kh-surface-raised)` | Select background at rest. |
| `--kh-select-bg-hover` | `var(--kh-interaction-hover)` | Select background under the pointer. |
| `--kh-select-bg-focus` | `var(--kh-surface-raised)` | Select background with keyboard focus. |
| `--kh-select-bg-disabled` | `var(--kh-interaction-disabled)` | Select background when it cannot be used. |
| `--kh-select-text` | `var(--kh-text-primary)` | Select text at rest. |
| `--kh-select-text-disabled` | `var(--kh-interaction-disabled-text)` | Select text when it cannot be used. |
| `--kh-select-border` | `var(--kh-border-control)` | Select border at rest. |
| `--kh-select-border-hover` | `var(--kh-border-strong)` | Select border under the pointer. |
| `--kh-select-border-focus` | `var(--kh-focus-color)` | Select border with keyboard focus. |
| `--kh-select-border-disabled` | `var(--kh-border-subtle)` | Select border when it cannot be used. |
| `--kh-select-arrow` | `var(--kh-text-muted)` | Select arrow at rest. |
| `--kh-select-arrow-hover` | `var(--kh-text-primary)` | Select arrow under the pointer. |
| `--kh-select-family` | `var(--kh-type-control-family)` | Select text: family. |
| `--kh-select-size` | `var(--kh-type-control-size)` | Select text: size. |
| `--kh-select-weight` | `var(--kh-type-body-weight)` | Select text: weight. |
| `--kh-select-leading` | `var(--kh-type-control-leading)` | Select text: line height. |
| `--kh-select-tracking` | `var(--kh-type-control-tracking)` | Select text: letter spacing. |
| `--kh-select-case` | `var(--kh-type-control-case)` | Select text: letter case. |
| `--kh-select-shadow` | `var(--kh-elevation-raised)` | The select's shadow: it opens a list, so it sits raised like a button. |

### Component: Dropdown menu

| Token | Default | Meaning |
| --- | --- | --- |
| `--kh-menu-bg` | `var(--kh-surface-overlay)` | Dropdown menu background at rest. |
| `--kh-menu-text` | `var(--kh-text-primary)` | Dropdown menu text at rest. |
| `--kh-menu-border` | `var(--kh-border-subtle)` | Dropdown menu border at rest. |
| `--kh-menu-family` | `var(--kh-type-small-family)` | Dropdown menu text: family. |
| `--kh-menu-size` | `var(--kh-type-small-size)` | Dropdown menu text: size. |
| `--kh-menu-weight` | `var(--kh-type-small-weight)` | Dropdown menu text: weight. |
| `--kh-menu-leading` | `var(--kh-type-small-leading)` | Dropdown menu text: line height. |
| `--kh-menu-tracking` | `var(--kh-type-small-tracking)` | Dropdown menu text: letter spacing. |
| `--kh-menu-case` | `var(--kh-type-small-case)` | Dropdown menu text: letter case. |
| `--kh-menu-shadow` | `var(--kh-elevation-overlay)` | The menu's shadow. |
| `--kh-menu-radius` | `var(--kh-radius-medium)` | The menu's corners. |

### Component: Dropdown menu item

| Token | Default | Meaning |
| --- | --- | --- |
| `--kh-menu-item-bg` | `transparent` | Dropdown menu item background at rest. |
| `--kh-menu-item-bg-hover` | `var(--kh-interaction-hover)` | Dropdown menu item background under the pointer. |
| `--kh-menu-item-bg-focus` | `var(--kh-interaction-hover)` | Dropdown menu item background with keyboard focus. |
| `--kh-menu-item-bg-selected` | `var(--kh-interaction-selected)` | Dropdown menu item background when chosen or on. |
| `--kh-menu-item-text` | `var(--kh-text-primary)` | Dropdown menu item text at rest. |
| `--kh-menu-item-text-hover` | `var(--kh-text-primary)` | Dropdown menu item text under the pointer. |
| `--kh-menu-item-text-selected` | `var(--kh-text-primary)` | Dropdown menu item text when chosen or on. |

### Component: Search box

| Token | Default | Meaning |
| --- | --- | --- |
| `--kh-search-bg` | `var(--kh-surface-sunken)` | Search box background at rest. |
| `--kh-search-bg-hover` | `var(--kh-surface-sunken)` | Search box background under the pointer. |
| `--kh-search-bg-focus` | `var(--kh-surface-raised)` | Search box background with keyboard focus. |
| `--kh-search-text` | `var(--kh-text-primary)` | Search box text at rest. |
| `--kh-search-border` | `var(--kh-border-default)` | Search box border at rest. |
| `--kh-search-border-hover` | `var(--kh-border-control)` | Search box border under the pointer. |
| `--kh-search-border-focus` | `var(--kh-focus-color)` | Search box border with keyboard focus. |
| `--kh-search-placeholder` | `var(--kh-text-muted)` | Search box placeholder text at rest. |
| `--kh-search-family` | `var(--kh-type-control-family)` | Search box text: family. |
| `--kh-search-size` | `var(--kh-type-control-size)` | Search box text: size. |
| `--kh-search-weight` | `var(--kh-type-body-weight)` | Search box text: weight. |
| `--kh-search-leading` | `var(--kh-type-control-leading)` | Search box text: line height. |
| `--kh-search-tracking` | `var(--kh-type-control-tracking)` | Search box text: letter spacing. |
| `--kh-search-case` | `var(--kh-type-control-case)` | Search box text: letter case. |
| `--kh-search-width` | `400px` | The widest the search box grows in the header. |

### Component: Key hint

| Token | Default | Meaning |
| --- | --- | --- |
| `--kh-kbd-bg` | `var(--kh-surface-raised)` | Key hint background at rest. |
| `--kh-kbd-text` | `var(--kh-text-muted)` | Key hint text at rest. |
| `--kh-kbd-border` | `var(--kh-border-default)` | Key hint border at rest. |
| `--kh-kbd-family` | `var(--kh-type-meta-family)` | Key hint text: family. |
| `--kh-kbd-size` | `var(--kh-type-meta-size)` | Key hint text: size. |
| `--kh-kbd-weight` | `var(--kh-type-meta-weight)` | Key hint text: weight. |
| `--kh-kbd-leading` | `var(--kh-type-meta-leading)` | Key hint text: line height. |
| `--kh-kbd-tracking` | `var(--kh-type-meta-tracking)` | Key hint text: letter spacing. |
| `--kh-kbd-case` | `var(--kh-type-meta-case)` | Key hint text: letter case. |

### Component: Search highlight

| Token | Default | Meaning |
| --- | --- | --- |
| `--kh-highlight-bg` | `var(--kh-accent-surface)` | Search highlight background at rest. |
| `--kh-highlight-text` | `var(--kh-text-primary)` | Search highlight text at rest. |

### Component: Chip

| Token | Default | Meaning |
| --- | --- | --- |
| `--kh-chip-bg` | `var(--kh-surface-raised)` | Chip background at rest. |
| `--kh-chip-bg-hover` | `var(--kh-interaction-hover)` | Chip background under the pointer. |
| `--kh-chip-bg-pressed` | `var(--kh-interaction-pressed)` | Chip background while pressed. |
| `--kh-chip-bg-focus` | `var(--kh-surface-raised)` | Chip background with keyboard focus. |
| `--kh-chip-bg-selected` | `var(--kh-interaction-selected)` | Chip background when chosen or on. |
| `--kh-chip-bg-disabled` | `transparent` | Chip background when it cannot be used. |
| `--kh-chip-text` | `var(--kh-text-secondary)` | Chip text at rest. |
| `--kh-chip-text-hover` | `var(--kh-text-primary)` | Chip text under the pointer. |
| `--kh-chip-text-pressed` | `var(--kh-text-primary)` | Chip text while pressed. |
| `--kh-chip-text-focus` | `var(--kh-text-primary)` | Chip text with keyboard focus. |
| `--kh-chip-text-selected` | `var(--kh-interaction-selected-text)` | Chip text when chosen or on. |
| `--kh-chip-text-disabled` | `var(--kh-interaction-disabled-text)` | Chip text when it cannot be used. |
| `--kh-chip-border` | `var(--kh-border-control)` | Chip border at rest. |
| `--kh-chip-border-hover` | `var(--kh-border-strong)` | Chip border under the pointer. |
| `--kh-chip-border-pressed` | `var(--kh-border-strong)` | Chip border while pressed. |
| `--kh-chip-border-focus` | `var(--kh-border-control)` | Chip border with keyboard focus. |
| `--kh-chip-border-selected` | `var(--kh-interaction-selected-border)` | Chip border when chosen or on. |
| `--kh-chip-border-disabled` | `var(--kh-border-subtle)` | Chip border when it cannot be used. |
| `--kh-chip-family` | `var(--kh-type-meta-family)` | Chip text: family. |
| `--kh-chip-size` | `var(--kh-type-meta-size)` | Chip text: size. |
| `--kh-chip-weight` | `var(--kh-type-meta-weight)` | Chip text: weight. |
| `--kh-chip-leading` | `var(--kh-type-meta-leading)` | Chip text: line height. |
| `--kh-chip-tracking` | `var(--kh-type-meta-tracking)` | Chip text: letter spacing. |
| `--kh-chip-case` | `var(--kh-type-meta-case)` | Chip text: letter case. |
| `--kh-chip-height` | `var(--kh-control-height-small)` | The height of a chip. |
| `--kh-chip-radius` | `var(--kh-radius-round)` | The corners of a chip. |

### Component: Filter chip

| Token | Default | Meaning |
| --- | --- | --- |
| `--kh-filter-chip-bg` | `var(--kh-chip-bg)` | Filter chip background at rest. |
| `--kh-filter-chip-bg-hover` | `var(--kh-chip-bg-hover)` | Filter chip background under the pointer. |
| `--kh-filter-chip-bg-pressed` | `var(--kh-chip-bg-pressed)` | Filter chip background while pressed. |
| `--kh-filter-chip-bg-focus` | `var(--kh-chip-bg-focus)` | Filter chip background with keyboard focus. |
| `--kh-filter-chip-bg-selected` | `var(--kh-chip-bg-selected)` | Filter chip background when chosen or on. |
| `--kh-filter-chip-bg-disabled` | `var(--kh-chip-bg-disabled)` | Filter chip background when it cannot be used. |
| `--kh-filter-chip-text` | `var(--kh-chip-text)` | Filter chip text at rest. |
| `--kh-filter-chip-text-hover` | `var(--kh-chip-text-hover)` | Filter chip text under the pointer. |
| `--kh-filter-chip-text-pressed` | `var(--kh-chip-text-pressed)` | Filter chip text while pressed. |
| `--kh-filter-chip-text-focus` | `var(--kh-chip-text-focus)` | Filter chip text with keyboard focus. |
| `--kh-filter-chip-text-selected` | `var(--kh-chip-text-selected)` | Filter chip text when chosen or on. |
| `--kh-filter-chip-text-disabled` | `var(--kh-chip-text-disabled)` | Filter chip text when it cannot be used. |
| `--kh-filter-chip-border` | `var(--kh-chip-border)` | Filter chip border at rest. |
| `--kh-filter-chip-border-hover` | `var(--kh-chip-border-hover)` | Filter chip border under the pointer. |
| `--kh-filter-chip-border-pressed` | `var(--kh-chip-border-pressed)` | Filter chip border while pressed. |
| `--kh-filter-chip-border-focus` | `var(--kh-chip-border-focus)` | Filter chip border with keyboard focus. |
| `--kh-filter-chip-border-selected` | `var(--kh-chip-border-selected)` | Filter chip border when chosen or on. |
| `--kh-filter-chip-border-disabled` | `var(--kh-chip-border-disabled)` | Filter chip border when it cannot be used. |

### Component: Tag

| Token | Default | Meaning |
| --- | --- | --- |
| `--kh-tag-bg` | `var(--kh-surface-sunken)` | Tag background at rest. |
| `--kh-tag-text` | `var(--kh-text-secondary)` | Tag text at rest. |
| `--kh-tag-border` | `transparent` | Tag border at rest. |
| `--kh-tag-family` | `var(--kh-type-meta-family)` | Tag text: family. |
| `--kh-tag-size` | `var(--kh-type-meta-size)` | Tag text: size. |
| `--kh-tag-weight` | `var(--kh-type-meta-weight)` | Tag text: weight. |
| `--kh-tag-leading` | `var(--kh-type-meta-leading)` | Tag text: line height. |
| `--kh-tag-tracking` | `var(--kh-type-meta-tracking)` | Tag text: letter spacing. |
| `--kh-tag-case` | `var(--kh-type-meta-case)` | Tag text: letter case. |
| `--kh-tag-radius` | `var(--kh-radius-small)` | The corners of a tag. |

### Component: Badge

| Token | Default | Meaning |
| --- | --- | --- |
| `--kh-badge-bg` | `var(--kh-surface-sunken)` | Badge background at rest. |
| `--kh-badge-text` | `var(--kh-text-secondary)` | Badge text at rest. |
| `--kh-badge-border` | `var(--kh-border-subtle)` | Badge border at rest. |
| `--kh-badge-family` | `var(--kh-type-meta-family)` | Badge text: family. |
| `--kh-badge-size` | `var(--kh-type-meta-size)` | Badge text: size. |
| `--kh-badge-weight` | `var(--kh-type-meta-weight)` | Badge text: weight. |
| `--kh-badge-leading` | `var(--kh-type-meta-leading)` | Badge text: line height. |
| `--kh-badge-tracking` | `var(--kh-type-meta-tracking)` | Badge text: letter spacing. |
| `--kh-badge-case` | `var(--kh-type-meta-case)` | Badge text: letter case. |
| `--kh-badge-radius` | `var(--kh-radius-small)` | The corners of a badge. |

### Component: Warning badge

| Token | Default | Meaning |
| --- | --- | --- |
| `--kh-badge-warning-bg` | `var(--kh-state-warning-surface)` | Warning badge background at rest. |
| `--kh-badge-warning-text` | `var(--kh-state-warning)` | Warning badge text at rest. |
| `--kh-badge-warning-border` | `var(--kh-state-warning)` | Warning badge border at rest. |

### Component: Counter

| Token | Default | Meaning |
| --- | --- | --- |
| `--kh-counter-bg` | `var(--kh-accent)` | Counter background at rest. |
| `--kh-counter-text` | `var(--kh-accent-text)` | Counter text at rest. |
| `--kh-counter-family` | `var(--kh-type-meta-family)` | Counter text: family. |
| `--kh-counter-size` | `var(--kh-type-micro-size)` | Counter text: size. |
| `--kh-counter-weight` | `var(--kh-type-label-weight)` | Counter text: weight. |
| `--kh-counter-leading` | `var(--kh-type-meta-leading)` | Counter text: line height. |
| `--kh-counter-tracking` | `var(--kh-type-meta-tracking)` | Counter text: letter spacing. |
| `--kh-counter-case` | `var(--kh-type-meta-case)` | Counter text: letter case. |
| `--kh-counter-radius` | `var(--kh-radius-round)` | The corners of a counter. |

### Component: Notification badge

| Token | Default | Meaning |
| --- | --- | --- |
| `--kh-notify-bg` | `var(--kh-accent)` | The change icon with its count on the settings button and in the section list: background. Calm, never alarming. |
| `--kh-notify-text` | `var(--kh-accent-text)` | The change icon and its count. |
| `--kh-notify-ring` | `var(--kh-header-bg)` | The ring that sets the badge off from the button under it. |
| `--kh-notify-family` | `var(--kh-type-meta-family)` | Notification badge text: family. |
| `--kh-notify-size` | `var(--kh-type-micro-size)` | Notification badge text: size. |
| `--kh-notify-weight` | `var(--kh-type-label-weight)` | Notification badge text: weight. |
| `--kh-notify-diameter` | `18px` | The size of the notification circle. |
| `--kh-notify-shadow` | `0 0 0 2px var(--kh-notify-ring)` | The ring around the notification circle. |

### Component: Entry mark

| Token | Default | Meaning |
| --- | --- | --- |
| `--kh-mark-new-bg` | `var(--kh-attention-surface)` | The New mark on an entry added since the last compaction: background. |
| `--kh-mark-new-text` | `var(--kh-attention-strong)` | The New mark: text. |
| `--kh-mark-new-border` | `var(--kh-attention-strong)` | The New mark: border. |
| `--kh-mark-compacted-bg` | `var(--kh-surface-sunken)` | The Compacted mark on a line that sums up earlier entries: background. |
| `--kh-mark-compacted-text` | `var(--kh-text-secondary)` | The Compacted mark: text. |
| `--kh-mark-compacted-border` | `var(--kh-border-subtle)` | The Compacted mark: border. |
| `--kh-mark-radius` | `var(--kh-radius-small)` | The corners of an entry mark. |
| `--kh-mark-kit-bg` | `var(--kh-surface-sunken)` | The Kit default origin label background. |
| `--kh-mark-kit-text` | `var(--kh-text-secondary)` | The Kit default origin label text. |
| `--kh-mark-edited-bg` | `var(--kh-attention-surface)` | The Edited by you mark on a kit text the owner changed: background. |
| `--kh-mark-edited-text` | `var(--kh-attention-strong)` | The Edited by you mark: text. |
| `--kh-mark-yours-bg` | `var(--kh-state-needs-you-surface)` | The Yours mark on an instruction the owner added: background. |
| `--kh-mark-yours-text` | `var(--kh-state-needs-you)` | The Yours mark: text. |

### Component: Project link

| Token | Default | Meaning |
| --- | --- | --- |
| `--kh-plink-bg` | `var(--kh-button-secondary-bg)` | The project name in the projects table, drawn as the control that opens it: background. |
| `--kh-plink-bg-hover` | `var(--kh-button-secondary-bg-hover)` | Project link background under the pointer. |
| `--kh-plink-text` | `var(--kh-link-text)` | Project link text. |
| `--kh-plink-text-hover` | `var(--kh-link-text-hover)` | Project link text under the pointer. |
| `--kh-plink-border` | `var(--kh-border-control)` | Project link border. |
| `--kh-plink-border-hover` | `var(--kh-accent)` | Project link border under the pointer. |
| `--kh-plink-radius` | `var(--kh-radius-medium)` | The corners of a project link. |
| `--kh-plink-height` | `calc(var(--kh-control-height) - 8px)` | The height of a project link. |

### Component: Back button

| Token | Default | Meaning |
| --- | --- | --- |
| `--kh-back-bg` | `transparent` | The button that leads back (to all projects, to all research): background. |
| `--kh-back-bg-hover` | `var(--kh-interaction-hover)` | Back button background under the pointer. |
| `--kh-back-text` | `var(--kh-link-text)` | Back button text and arrow. |
| `--kh-back-border` | `var(--kh-border-subtle)` | Back button border. |
| `--kh-back-radius` | `var(--kh-radius-medium)` | The corners of the back button. |
| `--kh-back-height` | `calc(var(--kh-control-height) - 4px)` | The height of the back button. |

### Component: Colour control

| Token | Default | Meaning |
| --- | --- | --- |
| `--kh-colour-swatch-size` | `var(--kh-control-height)` | The colour swatch beside a colour code: width and height. |
| `--kh-colour-swatch-border` | `var(--kh-border-control)` | The edge of the colour swatch. |
| `--kh-colour-swatch-radius` | `var(--kh-radius-medium)` | The corners of the colour swatch. |
| `--kh-colour-invalid` | `var(--kh-state-bad)` | The edge of a colour code that is not a colour. |

### Component: Expanding row

| Token | Default | Meaning |
| --- | --- | --- |
| `--kh-krow-bg` | `var(--kh-surface-panel)` | A row that opens in place, such as a change to review or a step of the install plan: background. |
| `--kh-krow-bg-open` | `var(--kh-surface-raised)` | An opened row: background. |
| `--kh-krow-border` | `var(--kh-border-subtle)` | The edge of an expanding row. |
| `--kh-krow-border-open` | `var(--kh-border-default)` | The edge of an opened row. |
| `--kh-krow-radius` | `var(--kh-radius-medium)` | The corners of an expanding row. |
| `--kh-krow-change-text` | `var(--kh-state-warning)` | What happened to a changed text, such as Edited. |

### Component: Status dot

| Token | Default | Meaning |
| --- | --- | --- |
| `--kh-status-dot-done` | `var(--kh-state-good)` | The dot of a done task. |
| `--kh-status-dot-doing` | `var(--kh-text-primary)` | The dot of a task in progress. |
| `--kh-status-dot-blocked` | `var(--kh-state-warning)` | The dot of a blocked task. |
| `--kh-status-dot-todo` | `var(--kh-border-control)` | The ring of the dot of a task not started; the other states fill their dot. |
| `--kh-status-dot-size` | `8px` | The size of a status dot. |

### Component: Tab

| Token | Default | Meaning |
| --- | --- | --- |
| `--kh-tab-text` | `var(--kh-text-muted)` | Tab text at rest. |
| `--kh-tab-text-hover` | `var(--kh-text-primary)` | Tab text under the pointer. |
| `--kh-tab-text-pressed` | `var(--kh-text-primary)` | Tab text while pressed. |
| `--kh-tab-text-focus` | `var(--kh-text-primary)` | Tab text with keyboard focus. |
| `--kh-tab-text-selected` | `var(--kh-text-primary)` | Tab text when chosen or on. |
| `--kh-tab-text-disabled` | `var(--kh-interaction-disabled-text)` | Tab text when it cannot be used. |
| `--kh-tab-bg` | `transparent` | Tab background at rest. |
| `--kh-tab-bg-hover` | `var(--kh-interaction-hover)` | Tab background under the pointer. |
| `--kh-tab-bg-pressed` | `var(--kh-interaction-pressed)` | Tab background while pressed. |
| `--kh-tab-bg-focus` | `transparent` | Tab background with keyboard focus. |
| `--kh-tab-bg-selected` | `transparent` | Tab background when chosen or on. |
| `--kh-tab-bg-disabled` | `transparent` | Tab background when it cannot be used. |
| `--kh-tab-indicator` | `transparent` | Tab indicator line at rest. |
| `--kh-tab-indicator-hover` | `var(--kh-border-default)` | Tab indicator line under the pointer. |
| `--kh-tab-indicator-selected` | `var(--kh-accent)` | Tab indicator line when chosen or on. |
| `--kh-tab-family` | `var(--kh-type-label-family)` | Tab text: family. |
| `--kh-tab-size` | `var(--kh-type-label-size)` | Tab text: size. |
| `--kh-tab-weight` | `var(--kh-type-label-weight)` | Tab text: weight. |
| `--kh-tab-leading` | `var(--kh-type-label-leading)` | Tab text: line height. |
| `--kh-tab-tracking` | `var(--kh-type-label-tracking)` | Tab text: letter spacing. |
| `--kh-tab-case` | `var(--kh-type-label-case)` | Tab text: letter case. |
| `--kh-tab-indicator-width` | `var(--kh-border-width-strong)` | The thickness of the line under the chosen tab. |

### Component: Tab list

| Token | Default | Meaning |
| --- | --- | --- |
| `--kh-tablist-border` | `var(--kh-border-subtle)` | Tab list border at rest. |

### Component: Sub tab

| Token | Default | Meaning |
| --- | --- | --- |
| `--kh-subtab-bg` | `transparent` | Sub tab background at rest. Sub tabs switch the view inside a tab. |
| `--kh-subtab-bg-hover` | `var(--kh-interaction-hover)` | Sub tab background under the pointer. |
| `--kh-subtab-bg-pressed` | `var(--kh-interaction-pressed)` | Sub tab background while pressed. |
| `--kh-subtab-bg-focus` | `transparent` | Sub tab background with keyboard focus. |
| `--kh-subtab-bg-selected` | `transparent` | Sub tab background when chosen: the line under it marks the choice. |
| `--kh-subtab-bg-disabled` | `transparent` | Sub tab background when it cannot be used. |
| `--kh-subtab-text` | `var(--kh-text-secondary)` | Sub tab text at rest. |
| `--kh-subtab-text-hover` | `var(--kh-text-primary)` | Sub tab text under the pointer. |
| `--kh-subtab-text-pressed` | `var(--kh-text-primary)` | Sub tab text while pressed. |
| `--kh-subtab-text-focus` | `var(--kh-text-primary)` | Sub tab text with keyboard focus. |
| `--kh-subtab-text-selected` | `var(--kh-text-primary)` | Sub tab text when chosen or on. |
| `--kh-subtab-text-disabled` | `var(--kh-interaction-disabled-text)` | Sub tab text when it cannot be used. |
| `--kh-subtab-family` | `var(--kh-type-control-family)` | Sub tab text: family. |
| `--kh-subtab-size` | `var(--kh-type-control-size)` | Sub tab text: size. |
| `--kh-subtab-weight` | `var(--kh-type-control-weight)` | Sub tab text: weight. |
| `--kh-subtab-leading` | `var(--kh-type-control-leading)` | Sub tab text: line height. |
| `--kh-subtab-tracking` | `var(--kh-type-control-tracking)` | Sub tab text: letter spacing. |
| `--kh-subtab-case` | `var(--kh-type-control-case)` | Sub tab text: letter case. |
| `--kh-subtab-height` | `calc(var(--kh-control-height) - 4px)` | The height of a sub tab. |
| `--kh-subtab-radius` | `var(--kh-radius-small)` | The corners of a sub tab. |
| `--kh-subtab-indicator` | `transparent` | The line under a sub tab at rest. |
| `--kh-subtab-indicator-hover` | `var(--kh-border-default)` | The line under a sub tab under the pointer. |
| `--kh-subtab-indicator-selected` | `var(--kh-accent)` | The line under the chosen sub tab. |
| `--kh-subtab-indicator-width` | `2px` | The thickness of the line under a sub tab. |

### Component: Table header

| Token | Default | Meaning |
| --- | --- | --- |
| `--kh-table-header-text` | `var(--kh-text-muted)` | Table header text at rest. |
| `--kh-table-header-text-hover` | `var(--kh-text-primary)` | Table header text under the pointer. |
| `--kh-table-header-text-selected` | `var(--kh-text-primary)` | Table header text when chosen or on. |
| `--kh-table-header-bg` | `transparent` | Table header background at rest. |
| `--kh-table-header-sticky-bg` | `var(--kh-surface-panel)` | Table header background while it stays in view over the rows scrolling under it. |
| `--kh-table-header-border` | `var(--kh-border-default)` | Table header border at rest. |
| `--kh-table-header-mark` | `var(--kh-border-control)` | The arrows of a heading that can sort its column. |
| `--kh-table-header-mark-selected` | `var(--kh-text-primary)` | The arrow of the heading the table is sorted by. |
| `--kh-table-header-family` | `var(--kh-type-meta-family)` | Table header text: family. |
| `--kh-table-header-size` | `var(--kh-type-meta-size)` | Table header text: size. |
| `--kh-table-header-weight` | `var(--kh-type-label-weight)` | Table header text: weight. |
| `--kh-table-header-leading` | `var(--kh-type-meta-leading)` | Table header text: line height. |
| `--kh-table-header-tracking` | `var(--kh-type-meta-tracking)` | Table header text: letter spacing. |
| `--kh-table-header-case` | `var(--kh-type-meta-case)` | Table header text: letter case. |

### Component: Table row

| Token | Default | Meaning |
| --- | --- | --- |
| `--kh-table-row-bg` | `transparent` | Table row background at rest. |
| `--kh-table-row-bg-hover` | `var(--kh-interaction-hover)` | Table row background under the pointer. |
| `--kh-table-row-bg-selected` | `var(--kh-interaction-selected)` | Table row background when chosen or on. |
| `--kh-table-row-text` | `var(--kh-text-primary)` | Table row text at rest. |
| `--kh-table-row-border` | `var(--kh-border-subtle)` | Table row border at rest. |
| `--kh-table-row-family` | `var(--kh-type-small-family)` | Table row text: family. |
| `--kh-table-row-size` | `var(--kh-type-small-size)` | Table row text: size. |
| `--kh-table-row-weight` | `var(--kh-type-small-weight)` | Table row text: weight. |
| `--kh-table-row-leading` | `var(--kh-type-small-leading)` | Table row text: line height. |
| `--kh-table-row-tracking` | `var(--kh-type-small-tracking)` | Table row text: letter spacing. |
| `--kh-table-row-case` | `var(--kh-type-small-case)` | Table row text: letter case. |
| `--kh-table-row-padding-y` | `var(--kh-space-4)` | The space above and below the text of a row. |
| `--kh-table-row-padding-y-compact` | `var(--kh-space-2)` | The same space when Settings, Appearance, Density is compact. |
| `--kh-table-row-padding-x` | `var(--kh-space-5)` | The space between columns. |
| `--kh-table-row-inset` | `var(--kh-space-4)` | How far a row's background reaches past its text at each end, so the text stays on the panel's edge line. |

### Component: Table number

| Token | Default | Meaning |
| --- | --- | --- |
| `--kh-table-number-text` | `var(--kh-text-primary)` | Table number text at rest. |
| `--kh-table-number-figures` | `var(--kh-figures-tabular)` | Figures in table columns. |

### Component: Expandable row

| Token | Default | Meaning |
| --- | --- | --- |
| `--kh-disclosure-bg` | `transparent` | Expandable row background at rest. |
| `--kh-disclosure-bg-hover` | `var(--kh-interaction-hover)` | Expandable row background under the pointer. |
| `--kh-disclosure-bg-focus` | `var(--kh-interaction-hover)` | Expandable row background with keyboard focus. |
| `--kh-disclosure-bg-open` | `transparent` | Expandable row background when open. |
| `--kh-disclosure-text` | `var(--kh-text-primary)` | Expandable row text at rest. |
| `--kh-disclosure-text-hover` | `var(--kh-text-primary)` | Expandable row text under the pointer. |
| `--kh-disclosure-marker` | `var(--kh-text-muted)` | Expandable row open and close marker at rest. |
| `--kh-disclosure-marker-hover` | `var(--kh-text-primary)` | Expandable row open and close marker under the pointer. |
| `--kh-disclosure-marker-open` | `var(--kh-text-primary)` | Expandable row open and close marker when open. |
| `--kh-disclosure-family` | `var(--kh-type-small-family)` | Expandable row text: family. |
| `--kh-disclosure-size` | `var(--kh-type-small-size)` | Expandable row text: size. |
| `--kh-disclosure-weight` | `var(--kh-type-small-weight)` | Expandable row text: weight. |
| `--kh-disclosure-leading` | `var(--kh-type-small-leading)` | Expandable row text: line height. |
| `--kh-disclosure-tracking` | `var(--kh-type-small-tracking)` | Expandable row text: letter spacing. |
| `--kh-disclosure-case` | `var(--kh-type-small-case)` | Expandable row text: letter case. |

### Component: Expandable row details

| Token | Default | Meaning |
| --- | --- | --- |
| `--kh-disclosure-body-text` | `var(--kh-text-secondary)` | Expandable row details text at rest. |
| `--kh-disclosure-body-bg` | `transparent` | Expandable row details background at rest. |
| `--kh-disclosure-body-family` | `var(--kh-type-small-family)` | Expandable row details text: family. |
| `--kh-disclosure-body-size` | `var(--kh-type-small-size)` | Expandable row details text: size. |
| `--kh-disclosure-body-weight` | `var(--kh-type-small-weight)` | Expandable row details text: weight. |
| `--kh-disclosure-body-leading` | `var(--kh-type-small-leading)` | Expandable row details text: line height. |
| `--kh-disclosure-body-tracking` | `var(--kh-type-small-tracking)` | Expandable row details text: letter spacing. |
| `--kh-disclosure-body-case` | `var(--kh-type-small-case)` | Expandable row details text: letter case. |

### Component: Panel

| Token | Default | Meaning |
| --- | --- | --- |
| `--kh-panel-bg` | `var(--kh-surface-panel)` | Panel background at rest. |
| `--kh-panel-border` | `var(--kh-border-subtle)` | Panel border at rest. |
| `--kh-panel-radius` | `var(--kh-radius-large)` | The corners of panels. |
| `--kh-panel-shadow` | `var(--kh-elevation-panel)` | The shadow of a panel. |
| `--kh-panel-padding` | `var(--kh-space-6)` | The space inside a panel. |

### Component: Card

| Token | Default | Meaning |
| --- | --- | --- |
| `--kh-card-bg` | `var(--kh-surface-panel)` | Card background at rest. |
| `--kh-card-bg-hover` | `var(--kh-interaction-hover)` | Card background under the pointer. |
| `--kh-card-border` | `var(--kh-border-subtle)` | Card border at rest. |
| `--kh-card-border-hover` | `var(--kh-border-default)` | Card border under the pointer. |
| `--kh-card-radius` | `var(--kh-radius-large)` | The corners of cards. |
| `--kh-card-shadow` | `var(--kh-shadow-none)` | The shadow of a card. |

### Component: Totals strip

| Token | Default | Meaning |
| --- | --- | --- |
| `--kh-totals-bg` | `var(--kh-panel-bg)` | Totals strip background at rest. |
| `--kh-totals-border` | `var(--kh-panel-border)` | Totals strip border at rest. |
| `--kh-totals-label` | `var(--kh-text-secondary)` | Totals strip label at rest. |
| `--kh-totals-number` | `var(--kh-text-primary)` | Totals strip number at rest. |
| `--kh-totals-hot` | `var(--kh-state-needs-you)` | Totals strip hot at rest. |
| `--kh-totals-hot-bg` | `var(--kh-state-needs-you-surface)` | The background of the figure that waits for the user. |
| `--kh-totals-divider` | `var(--kh-border-subtle)` | Totals strip divider at rest. |
| `--kh-totals-family` | `var(--kh-type-meta-family)` | Totals strip text: family. |
| `--kh-totals-size` | `var(--kh-type-meta-size)` | Totals strip text: size. |
| `--kh-totals-weight` | `var(--kh-type-label-weight)` | Totals strip text: weight. |
| `--kh-totals-leading` | `var(--kh-type-meta-leading)` | Totals strip text: line height. |
| `--kh-totals-tracking` | `var(--kh-type-meta-tracking)` | Totals strip text: letter spacing. |
| `--kh-totals-case` | `var(--kh-type-meta-case)` | Totals strip text: letter case. |
| `--kh-totals-radius` | `var(--kh-panel-radius)` | The corners of the totals strip. |
| `--kh-totals-shadow` | `var(--kh-panel-shadow)` | The shadow of the totals strip. |
| `--kh-totals-number-family` | `var(--kh-type-number-family)` | The family of the large figures. |
| `--kh-totals-number-size` | `var(--kh-type-number-size)` | The size of the large figures. |
| `--kh-totals-number-weight` | `var(--kh-type-number-weight)` | The weight of the large figures. |
| `--kh-totals-number-leading` | `var(--kh-type-number-leading)` | The line height of the large figures. |
| `--kh-totals-number-tracking` | `var(--kh-type-number-tracking)` | The letter spacing of the large figures. |

### Component: Task bar

| Token | Default | Meaning |
| --- | --- | --- |
| `--kh-taskbar-track` | `var(--kh-data-track)` | The empty part of a task bar. |
| `--kh-taskbar-done` | `var(--kh-state-good)` | Done tasks. |
| `--kh-taskbar-doing` | `var(--kh-text-primary)` | Tasks in progress. |
| `--kh-taskbar-blocked` | `var(--kh-state-warning)` | Blocked tasks. |
| `--kh-taskbar-todo` | `var(--kh-border-default)` | Tasks to do. |
| `--kh-taskbar-height` | `8px` | The thickness of a task bar. |
| `--kh-taskbar-gap` | `var(--kh-space-1)` | The gap between the parts of a bar. |
| `--kh-taskbar-radius` | `var(--kh-radius-round)` | The corners of a bar. |

### Component: Progress bar

| Token | Default | Meaning |
| --- | --- | --- |
| `--kh-progress-track` | `var(--kh-data-track)` | The empty part of a progress bar. |
| `--kh-progress-fill` | `var(--kh-accent)` | The filled part of a progress bar. |
| `--kh-progress-height` | `8px` | The thickness of a progress bar. |

### Component: Chart

| Token | Default | Meaning |
| --- | --- | --- |
| `--kh-chart-label` | `var(--kh-text-muted)` | Chart label at rest. |
| `--kh-chart-family` | `var(--kh-type-meta-family)` | Chart text: family. |
| `--kh-chart-size` | `var(--kh-type-meta-size)` | Chart text: size. |
| `--kh-chart-weight` | `var(--kh-type-meta-weight)` | Chart text: weight. |
| `--kh-chart-leading` | `var(--kh-type-meta-leading)` | Chart text: line height. |
| `--kh-chart-tracking` | `var(--kh-type-meta-tracking)` | Chart text: letter spacing. |
| `--kh-chart-case` | `var(--kh-type-meta-case)` | Chart text: letter case. |
| `--kh-chart-series-1` | `var(--kh-data-1)` | Chart series 1. |
| `--kh-chart-series-2` | `var(--kh-data-2)` | Chart series 2. |
| `--kh-chart-series-3` | `var(--kh-data-3)` | Chart series 3. |
| `--kh-chart-series-4` | `var(--kh-data-4)` | Chart series 4. |
| `--kh-chart-series-5` | `var(--kh-data-5)` | Chart series 5. |
| `--kh-chart-series-6` | `var(--kh-data-6)` | Chart series 6. |
| `--kh-chart-series-7` | `var(--kh-data-7)` | Chart series 7. |
| `--kh-chart-series-8` | `var(--kh-data-8)` | Chart series 8. |
| `--kh-chart-assistant-claude` | `var(--kh-data-7)` | Claude Code in charts, legends, assistant tabs, host tags and notices. |
| `--kh-chart-assistant-codex` | `var(--kh-data-3)` | Codex in charts, legends, assistant tabs, host tags and notices. |
| `--kh-chart-assistant-antigravity` | `var(--kh-data-2)` | Antigravity CLI in charts, legends, assistant tabs, host tags and notices. |
| `--kh-chart-assistant-grok` | `var(--kh-data-1)` | Grok Build in charts, legends, assistant tabs, host tags and notices. |
| `--kh-chart-model-opus` | `var(--kh-data-7)` | Opus models. |
| `--kh-chart-model-sonnet` | `var(--kh-data-1)` | Sonnet models. |
| `--kh-chart-model-haiku` | `var(--kh-data-6)` | Haiku models. |
| `--kh-chart-model-other` | `var(--kh-data-neutral)` | Other models. |
| `--kh-chart-context-setup` | `var(--kh-data-neutral)` | Setup files in the context card. |
| `--kh-chart-context-project` | `var(--kh-border-default)` | Project notes in the context card. |
| `--kh-chart-context-status` | `var(--kh-data-3)` | The status record in the context card. |
| `--kh-chart-context-journal` | `var(--kh-data-4)` | The journal in the context card. |
| `--kh-chart-context-lessons` | `var(--kh-data-2)` | The lessons record in the context card. |
| `--kh-chart-context-decisions` | `var(--kh-data-1)` | The decisions record in the context card. |
| `--kh-chart-instr-global` | `var(--kh-data-1)` | Global, the texts every role gets, in the token bar of Settings > Instructions. |
| `--kh-chart-instr-orchestrator` | `var(--kh-data-2)` | The orchestrator's texts in the instructions token bar. |
| `--kh-chart-instr-helper` | `var(--kh-data-3)` | A helper's texts in the instructions token bar. |
| `--kh-chart-instr-reviewer` | `var(--kh-data-4)` | A reviewer's texts in the instructions token bar. |
| `--kh-chart-instr-on-request` | `var(--kh-data-5)` | Texts any role loads on request, in the instructions token bar. |
| `--kh-instr-bar-height` | `22px` | The height of the token bar above the instructions table. |
| `--kh-instr-part-min` | `4px` | The least width of a part of the token bar, so a small group stays visible and can be selected. |
| `--kh-instr-mark-width` | `4px` | The width of one mark in a group colour at the start of an instruction row. |
| `--kh-instr-marks-width` | `10px` | The width of the column of group marks, room for the marks of two groups. |
| `--kh-instr-weight-width` | `9rem` | The width of the weight column of the instructions table. |
| `--kh-instr-weight-height` | `6px` | The height of the small weight bar in an instruction row. |
| `--kh-instr-edit-width` | `5.5rem` | The width of the column of Edit buttons in the instructions table. |
| `--kh-chart-epic-neutral` | `var(--kh-data-neutral)` | Epics without a colour of their own. |
| `--kh-chart-epic-standing` | `var(--kh-text-muted)` | Standing work groups. |
| `--kh-chart-axis` | `var(--kh-border-default)` | Chart axes and baselines. |
| `--kh-chart-grid` | `var(--kh-border-subtle)` | Chart grid lines. |
| `--kh-chart-hover` | `var(--kh-interaction-hover)` | The band behind the bar under the pointer. |
| `--kh-chart-bar-gap` | `2px` | The surface gap between stacked bar parts. |
| `--kh-chart-height` | `85px` | The height of the token chart in the home view's totals strip. |
| `--kh-chart-trend-line` | `var(--kh-accent)` | The line of the context trend. |

### Component: Chart legend

| Token | Default | Meaning |
| --- | --- | --- |
| `--kh-legend-text` | `var(--kh-text-muted)` | Chart legend text at rest. |
| `--kh-legend-family` | `var(--kh-type-meta-family)` | Chart legend text: family. |
| `--kh-legend-size` | `var(--kh-type-meta-size)` | Chart legend text: size. |
| `--kh-legend-weight` | `var(--kh-type-meta-weight)` | Chart legend text: weight. |
| `--kh-legend-leading` | `var(--kh-type-meta-leading)` | Chart legend text: line height. |
| `--kh-legend-tracking` | `var(--kh-type-meta-tracking)` | Chart legend text: letter spacing. |
| `--kh-legend-case` | `var(--kh-type-meta-case)` | Chart legend text: letter case. |
| `--kh-legend-mark-size` | `8px` | The size of a legend's colour mark. |

### Component: Chart tooltip

| Token | Default | Meaning |
| --- | --- | --- |
| `--kh-chart-tooltip-bg` | `var(--kh-tooltip-bg)` | Chart tooltip background at rest. |
| `--kh-chart-tooltip-text` | `var(--kh-tooltip-text)` | Chart tooltip text at rest. |
| `--kh-chart-tooltip-border` | `var(--kh-tooltip-border)` | Chart tooltip border at rest. |
| `--kh-chart-tooltip-family` | `var(--kh-type-meta-family)` | Chart tooltip text: family. |
| `--kh-chart-tooltip-size` | `var(--kh-type-meta-size)` | Chart tooltip text: size. |
| `--kh-chart-tooltip-weight` | `var(--kh-type-meta-weight)` | Chart tooltip text: weight. |
| `--kh-chart-tooltip-leading` | `var(--kh-type-meta-leading)` | Chart tooltip text: line height. |
| `--kh-chart-tooltip-tracking` | `var(--kh-type-meta-tracking)` | Chart tooltip text: letter spacing. |
| `--kh-chart-tooltip-case` | `var(--kh-type-meta-case)` | Chart tooltip text: letter case. |
| `--kh-chart-tooltip-shadow` | `var(--kh-tooltip-shadow)` | The shadow of a chart tooltip. |

### Component: Diagram

| Token | Default | Meaning |
| --- | --- | --- |
| `--kh-diagram-family` | `var(--kh-type-meta-family)` | Diagram text: family. |
| `--kh-diagram-size` | `var(--kh-type-meta-size)` | Diagram text: size. |
| `--kh-diagram-weight` | `var(--kh-type-meta-weight)` | Diagram text: weight. |
| `--kh-diagram-leading` | `var(--kh-type-meta-leading)` | Diagram text: line height. |
| `--kh-diagram-tracking` | `var(--kh-type-meta-tracking)` | Diagram text: letter spacing. |
| `--kh-diagram-case` | `var(--kh-type-meta-case)` | Diagram text: letter case. |
| `--kh-diagram-node-bg` | `var(--kh-surface-panel)` | The fill of a node in the decision map. |
| `--kh-diagram-node-border` | `var(--kh-border-strong)` | The edge of a node. |
| `--kh-diagram-node-text` | `var(--kh-text-primary)` | The text of a node. |
| `--kh-diagram-node-meta` | `var(--kh-text-muted)` | The small text of a node. |
| `--kh-diagram-node-strong-bg` | `var(--kh-text-primary)` | The fill of the root and chosen nodes. |
| `--kh-diagram-node-strong-text` | `var(--kh-text-inverse)` | The text on a strong node. |
| `--kh-diagram-edge` | `var(--kh-border-strong)` | Lines between nodes. |
| `--kh-diagram-edge-current` | `var(--kh-text-primary)` | The line of the current path. |
| `--kh-diagram-pending` | `var(--kh-state-needs-you)` | Open questions in the map. |
| `--kh-diagram-abandoned` | `var(--kh-state-bad)` | Abandoned paths. |
| `--kh-diagram-faded-bg` | `var(--kh-interaction-hover)` | The fill of greyed nodes. |
| `--kh-diagram-faded-border` | `var(--kh-border-subtle)` | The edge of greyed nodes. |
| `--kh-diagram-badge-bg` | `var(--kh-interaction-hover)` | The fill of a small badge in the map. |
| `--kh-diagram-badge-border` | `var(--kh-border-subtle)` | The edge of a badge in the map. |
| `--kh-diagram-focus` | `var(--kh-text-primary)` | The edge of a node under the pointer or with focus. |

### Component: Tooltip

| Token | Default | Meaning |
| --- | --- | --- |
| `--kh-tooltip-bg` | `var(--kh-surface-overlay)` | Tooltip background at rest. |
| `--kh-tooltip-text` | `var(--kh-text-primary)` | Tooltip text at rest. |
| `--kh-tooltip-border` | `var(--kh-border-default)` | Tooltip border at rest. |
| `--kh-tooltip-family` | `var(--kh-type-meta-family)` | Tooltip text: family. |
| `--kh-tooltip-size` | `var(--kh-type-meta-size)` | Tooltip text: size. |
| `--kh-tooltip-weight` | `var(--kh-type-meta-weight)` | Tooltip text: weight. |
| `--kh-tooltip-leading` | `var(--kh-type-meta-leading)` | Tooltip text: line height. |
| `--kh-tooltip-tracking` | `var(--kh-type-meta-tracking)` | Tooltip text: letter spacing. |
| `--kh-tooltip-case` | `var(--kh-type-meta-case)` | Tooltip text: letter case. |
| `--kh-tooltip-shadow` | `var(--kh-elevation-overlay)` | The shadow of a tooltip. |
| `--kh-tooltip-radius` | `var(--kh-radius-medium)` | The corners of a tooltip. |
| `--kh-tooltip-muted` | `var(--kh-text-muted)` | Quiet lines inside a tooltip. |

### Component: Info button

| Token | Default | Meaning |
| --- | --- | --- |
| `--kh-info-text` | `var(--kh-text-muted)` | Info button text at rest. |
| `--kh-info-text-hover` | `var(--kh-text-primary)` | Info button text under the pointer. |
| `--kh-info-text-selected` | `var(--kh-text-primary)` | Info button text when chosen or on. |
| `--kh-info-warning` | `var(--kh-state-warning)` | An info button that warns. |

### Component: Dialog

| Token | Default | Meaning |
| --- | --- | --- |
| `--kh-dialog-bg` | `var(--kh-surface-overlay)` | Dialog background at rest. |
| `--kh-dialog-text` | `var(--kh-text-primary)` | Dialog text at rest. |
| `--kh-dialog-border` | `var(--kh-border-subtle)` | Dialog border at rest. |
| `--kh-dialog-scrim` | `var(--kh-surface-scrim)` | Dialog scrim at rest. |
| `--kh-dialog-family` | `var(--kh-type-body-family)` | Dialog text: family. |
| `--kh-dialog-size` | `var(--kh-type-body-size)` | Dialog text: size. |
| `--kh-dialog-weight` | `var(--kh-type-body-weight)` | Dialog text: weight. |
| `--kh-dialog-leading` | `var(--kh-type-body-leading)` | Dialog text: line height. |
| `--kh-dialog-tracking` | `var(--kh-type-body-tracking)` | Dialog text: letter spacing. |
| `--kh-dialog-case` | `var(--kh-type-body-case)` | Dialog text: letter case. |
| `--kh-dialog-shadow` | `var(--kh-elevation-overlay)` | The shadow of a dialog. |
| `--kh-dialog-radius` | `var(--kh-radius-large)` | The corners of a dialog. |
| `--kh-dialog-header-border` | `var(--kh-border-subtle)` | The line under a dialog's title. |
| `--kh-dialog-frame-bg` | `var(--kh-color-neutral-0)` | The background behind a previewed file: white, because most files expect it. |

### Component: Dialog title

| Token | Default | Meaning |
| --- | --- | --- |
| `--kh-dialog-title-text` | `var(--kh-text-primary)` | Dialog title text at rest. |
| `--kh-dialog-title-family` | `var(--kh-type-subsection-title-family)` | Dialog title text: family. |
| `--kh-dialog-title-size` | `var(--kh-type-subsection-title-size)` | Dialog title text: size. |
| `--kh-dialog-title-weight` | `var(--kh-type-subsection-title-weight)` | Dialog title text: weight. |
| `--kh-dialog-title-leading` | `var(--kh-type-subsection-title-leading)` | Dialog title text: line height. |
| `--kh-dialog-title-tracking` | `var(--kh-type-subsection-title-tracking)` | Dialog title text: letter spacing. |
| `--kh-dialog-title-case` | `var(--kh-type-subsection-title-case)` | Dialog title text: letter case. |

### Component: Settings categories

| Token | Default | Meaning |
| --- | --- | --- |
| `--kh-instr-open-bg` | `var(--kh-surface-raised)` | An instruction opened for editing: its background. |
| `--kh-instr-open-border` | `var(--kh-border-strong)` | An instruction opened for editing: its frame. |
| `--kh-instr-open-accent` | `var(--kh-accent)` | An instruction opened for editing: the bar on its starting edge. |
| `--kh-instr-open-shadow` | `none` | An instruction opened for editing: its shadow. |
| `--kh-instr-path-bg` | `var(--kh-surface-sunken)` | The file path tag beside an assistant in an instruction: background. |
| `--kh-instr-path-text` | `var(--kh-meta-text)` | The file path tag beside an assistant in an instruction: text. |
| `--kh-settings-nav-bg` | `var(--kh-surface-sunken)` | Settings categories background at rest. |
| `--kh-settings-nav-border` | `var(--kh-border-subtle)` | Settings categories border at rest. |

### Component: Settings category

| Token | Default | Meaning |
| --- | --- | --- |
| `--kh-settings-category-bg` | `transparent` | Settings category background at rest. |
| `--kh-settings-category-bg-hover` | `var(--kh-interaction-hover)` | Settings category background under the pointer. |
| `--kh-settings-category-bg-focus` | `var(--kh-interaction-hover)` | Settings category background with keyboard focus. |
| `--kh-settings-category-bg-selected` | `var(--kh-surface-raised)` | Settings category background when chosen or on. |
| `--kh-settings-category-text` | `var(--kh-text-secondary)` | Settings category text at rest. |
| `--kh-settings-category-text-hover` | `var(--kh-text-primary)` | Settings category text under the pointer. |
| `--kh-settings-category-text-focus` | `var(--kh-text-primary)` | Settings category text with keyboard focus. |
| `--kh-settings-category-text-selected` | `var(--kh-text-primary)` | Settings category text when chosen or on. |
| `--kh-settings-category-indicator` | `transparent` | Settings category indicator line at rest. |
| `--kh-settings-category-indicator-selected` | `var(--kh-accent)` | Settings category indicator line when chosen or on. |
| `--kh-settings-category-family` | `var(--kh-type-control-family)` | Settings category text: family. |
| `--kh-settings-category-size` | `var(--kh-type-control-size)` | Settings category text: size. |
| `--kh-settings-category-weight` | `var(--kh-type-control-weight)` | Settings category text: weight. |
| `--kh-settings-category-leading` | `var(--kh-type-control-leading)` | Settings category text: line height. |
| `--kh-settings-category-tracking` | `var(--kh-type-control-tracking)` | Settings category text: letter spacing. |
| `--kh-settings-category-case` | `var(--kh-type-control-case)` | Settings category text: letter case. |
| `--kh-settings-category-shadow-selected` | `var(--kh-elevation-raised)` | The shadow under the chosen settings category. |
| `--kh-settings-category-radius` | `var(--kh-radius-medium)` | The corners of a settings category. |

### Component: Settings row

| Token | Default | Meaning |
| --- | --- | --- |
| `--kh-settings-row-border` | `var(--kh-border-subtle)` | Settings row border at rest. |
| `--kh-settings-row-label` | `var(--kh-text-primary)` | Settings row label at rest. |
| `--kh-settings-row-family` | `var(--kh-type-small-family)` | Settings row text: family. |
| `--kh-settings-row-size` | `var(--kh-type-small-size)` | Settings row text: size. |
| `--kh-settings-row-weight` | `var(--kh-type-small-weight)` | Settings row text: weight. |
| `--kh-settings-row-leading` | `var(--kh-type-small-leading)` | Settings row text: line height. |
| `--kh-settings-row-tracking` | `var(--kh-type-small-tracking)` | Settings row text: letter spacing. |
| `--kh-settings-row-case` | `var(--kh-type-small-case)` | Settings row text: letter case. |
| `--kh-settings-row-status-ok` | `var(--kh-state-good)` | The word Saved beside a row. |
| `--kh-settings-row-status-error` | `var(--kh-state-bad)` | An error beside a row. |

### Component: Toast

| Token | Default | Meaning |
| --- | --- | --- |
| `--kh-toast-bg` | `var(--kh-surface-overlay)` | Toast background at rest. |
| `--kh-toast-text` | `var(--kh-text-primary)` | Toast text at rest. |
| `--kh-toast-border` | `var(--kh-border-default)` | Toast border at rest. |
| `--kh-toast-family` | `var(--kh-type-meta-family)` | Toast text: family. |
| `--kh-toast-size` | `var(--kh-type-meta-size)` | Toast text: size. |
| `--kh-toast-weight` | `var(--kh-type-meta-weight)` | Toast text: weight. |
| `--kh-toast-leading` | `var(--kh-type-meta-leading)` | Toast text: line height. |
| `--kh-toast-tracking` | `var(--kh-type-meta-tracking)` | Toast text: letter spacing. |
| `--kh-toast-case` | `var(--kh-type-meta-case)` | Toast text: letter case. |
| `--kh-toast-good` | `var(--kh-state-good)` | A toast that confirms. |
| `--kh-toast-bad` | `var(--kh-state-bad)` | A toast that reports an error. |
| `--kh-toast-shadow` | `var(--kh-elevation-raised)` | The shadow of a toast. |

### Component: Note

| Token | Default | Meaning |
| --- | --- | --- |
| `--kh-note-bg` | `var(--kh-state-warning-surface)` | Note background at rest. |
| `--kh-note-text` | `var(--kh-state-warning)` | Note text at rest. |
| `--kh-note-border` | `var(--kh-state-warning)` | Note border at rest. |
| `--kh-note-family` | `var(--kh-type-meta-family)` | Note text: family. |
| `--kh-note-size` | `var(--kh-type-meta-size)` | Note text: size. |
| `--kh-note-weight` | `var(--kh-type-meta-weight)` | Note text: weight. |
| `--kh-note-leading` | `var(--kh-type-meta-leading)` | Note text: line height. |
| `--kh-note-tracking` | `var(--kh-type-meta-tracking)` | Note text: letter spacing. |
| `--kh-note-case` | `var(--kh-type-meta-case)` | Note text: letter case. |

### Component: Error note

| Token | Default | Meaning |
| --- | --- | --- |
| `--kh-note-error-text` | `var(--kh-state-bad)` | Error note text at rest. |

### Component: Empty state

| Token | Default | Meaning |
| --- | --- | --- |
| `--kh-empty-text` | `var(--kh-text-muted)` | Empty state text at rest. |
| `--kh-empty-family` | `var(--kh-type-small-family)` | Empty state text: family. |
| `--kh-empty-size` | `var(--kh-type-small-size)` | Empty state text: size. |
| `--kh-empty-weight` | `var(--kh-type-small-weight)` | Empty state text: weight. |
| `--kh-empty-leading` | `var(--kh-type-small-leading)` | Empty state text: line height. |
| `--kh-empty-tracking` | `var(--kh-type-small-tracking)` | Empty state text: letter spacing. |
| `--kh-empty-case` | `var(--kh-type-small-case)` | Empty state text: letter case. |

### Component: Code block

| Token | Default | Meaning |
| --- | --- | --- |
| `--kh-code-bg` | `var(--kh-surface-sunken)` | Code block background at rest. |
| `--kh-code-text` | `var(--kh-text-primary)` | Code block text at rest. |
| `--kh-code-border` | `var(--kh-border-subtle)` | Code block border at rest. |
| `--kh-code-family` | `var(--kh-type-code-family)` | Code block text: family. |
| `--kh-code-size` | `var(--kh-type-code-size)` | Code block text: size. |
| `--kh-code-weight` | `var(--kh-type-code-weight)` | Code block text: weight. |
| `--kh-code-leading` | `var(--kh-type-code-leading)` | Code block text: line height. |
| `--kh-code-tracking` | `var(--kh-type-code-tracking)` | Code block text: letter spacing. |
| `--kh-code-case` | `var(--kh-type-code-case)` | Code block text: letter case. |
| `--kh-code-radius` | `var(--kh-radius-small)` | The corners of code. |
| `--kh-code-padding` | `var(--kh-space-4)` | The space inside a code block. |

### Component: Quote

| Token | Default | Meaning |
| --- | --- | --- |
| `--kh-quote-text` | `var(--kh-text-muted)` | Quote text at rest. |
| `--kh-quote-border` | `var(--kh-border-default)` | Quote border at rest. |

### Component: Scrollbar

| Token | Default | Meaning |
| --- | --- | --- |
| `--kh-scrollbar-thumb` | `var(--kh-border-control)` | The part of a scrollbar you drag. |
| `--kh-scrollbar-track` | `transparent` | The groove of a scrollbar. |
| `--kh-scrollbar-width` | `thin` | auto or thin. |

### Component: Focus ring

| Token | Default | Meaning |
| --- | --- | --- |
| `--kh-focus-ring-color` | `var(--kh-focus-color)` | The colour of the keyboard focus ring. |
| `--kh-focus-ring-width` | `var(--kh-focus-width)` | Its width. |
| `--kh-focus-ring-offset` | `var(--kh-focus-offset)` | Its gap from the element. |
| `--kh-focus-ring-style` | `solid` | Its line style. |

### Component: Motion

| Token | Default | Meaning |
| --- | --- | --- |
| `--kh-motion-hover` | `var(--kh-duration-fast)` | How fast hover changes. |
| `--kh-motion-open` | `var(--kh-duration-normal)` | How fast things open. |
| `--kh-motion-easing` | `var(--kh-easing-standard)` | The easing of every change. |
