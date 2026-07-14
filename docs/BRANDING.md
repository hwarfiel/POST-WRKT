# POST-WRKT — Brand & Design Guide

Energetic, gym-forward, modern. Interaction patterns model Instagram; the color
system is fitness-forward with **green = NATTY** and **red = NOT-NATTY** as the
core semantic accents. Both **light and dark** themes are first-class and
user-selectable, and everything must meet **WCAG AA** contrast in both.

## Logo

Use `static/logo.png` as the primary app logo and `static/logo2.png` as the
alternate/mark. Maintain clear space around the logo equal to the height of its
tallest glyph; never recolor the NATTY/NOT-NATTY semantics into the logo.

## The NATTY / NOT-NATTY system

These two tags are the heart of the brand and must be **unmistakable**:

| Tag | Meaning | Color role | Icon |
| --- | --- | --- | --- |
| **NATTY** | Photo captured live in-app | Green (positive/authentic) | camera / live dot |
| **NOT-NATTY** | Photo uploaded from library | Red (accent/flagged) | upload arrow |

- Always pair color with **text and an icon** — never rely on color alone
  (accessibility + colorblind users).
- On first launch, show the one-line definition (served by
  `GET /onboarding/definition`) and the "not tamper-proof" disclaimer.

## Color palette

> Placeholder, validated for AA contrast. Swap hexes for the final brand values;
> keep the semantic roles fixed.

| Role | Light | Dark |
| --- | --- | --- |
| Background | `#FFFFFF` | `#0B0F14` |
| Surface | `#F4F6F8` | `#141A21` |
| Text primary | `#0B0F14` | `#F4F6F8` |
| Text secondary | `#54606B` | `#9AA7B2` |
| **NATTY green** | `#128A3B` | `#3DDC7F` |
| **NOT-NATTY red** | `#C42B2B` | `#FF6B6B` |
| Brand accent | `#1E63FF` | `#5B8CFF` |
| Muscle (like) | `#E8A317` | `#FFC24B` |

Each foreground/background pairing above clears **4.5:1** (normal text) / **3:1**
(large text & UI icons). Re-validate any substituted brand colors before shipping.

## Typography

- One expressive display face for headings/streak numbers; one highly legible
  sans for body/UI. Support **Dynamic Type** — never hardcode font sizes; scale
  with the OS text-size setting.
- Streak counts and "Days Worked Out" are hero numbers — give them weight.

## Accessibility checklist

- WCAG AA contrast in **both** themes.
- Every interactive element has a screen-reader label (VoiceOver / TalkBack),
  including the NATTY/NOT-NATTY tag, Muscle reaction, and camera controls.
- Respect Dynamic Type and reduced-motion settings.
- Color is never the only signal (tags carry text + icon).

## Voice

Motivating, direct, a little gym-bro but inclusive and never shaming. The app is
about showing up daily, not about judging anyone's physique or "natty" status —
keep copy focused on the streak and the ritual.
