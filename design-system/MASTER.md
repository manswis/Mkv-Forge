# Mkv-Forge — Design System (Master)

**Project:** Mkv-Forge (media muxer / converter / editor)  
**Stack:** HTML + Tailwind CSS + Alpine.js + vanilla JS, served via FastAPI  
**Platform:** Desktop web (not mobile-native)  
**Theme:** Dark-first, Light secondary, user-selectable accent (blue, indigo, emerald, violet, rose, amber)  
**Source of truth:** `frontend/input.css` (CSS custom properties) + `app/static/js/theme.js` (runtime theme application)  
**Compiled output:** `app/static/css/app.css` (Tailwind CLI build)  
**Generated with:** ui-ux-pro-max skill  

---

## 1. Product Profile

| Attribute | Value |
|-----------|-------|
| Product type | Tool — media muxer / audio converter / file editor |
| Target audience | Media enthusiasts, power users (desktop workflow) |
| Primary screen | File Editor (track list, audio conversion panel, job preview) |
| Supporting screens | Library / folder explorer, job progress, settings |
| Style keywords | Dark, cinematic, technical, precision, clean, premium, developer, high-end utility |
| Mode support | Dark (primary), Light (secondary) |

**Closest skill palette matches:** Developer Tool / IDE, Scanner & Document Manager, Short Video Editor.

---

## 2. Color Tokens

### 2.1 Surface Tokens (Dark Mode — `html.dark`)

| Token | CSS Variable | RGB | Hex | Usage |
|-------|-------------|-----|-----|-------|
| Canvas (page bg) | `--rgb-canvas` | `9 9 11` | `#09090b` | Main page background |
| Surface (card/panel bg) | `--rgb-surface` | `17 17 20` | `#111114` | Cards, panels, modals, track rows |
| Elevated (hover/active) | `--rgb-elevated` | `24 24 28` | `#18181c` | Hovered rows, active buttons |
| Inset (input/inner) | `--rgb-inset` | `13 13 16` | `#0d0d10` | Input fields, inner borders |
| Hairline (subtle divider) | `--rgb-hairline` | `39 39 42` | `#27272a` | Dividers, subtle borders |
| Text primary | `--rgb-text-primary` | `244 244 245` | `#f4f4f5` | Headings, main labels |
| Text secondary | `--rgb-text-secondary` | `161 161 170` | `#a1a1aa` | Captions, metadata |
| Text muted | `--rgb-text-muted` | `113 113 122` | `#71717a` | Disabled text, placeholders |

### 2.2 Surface Tokens (Light Mode — `:root`, `html.light`)

| Token | CSS Variable | RGB | Hex | Usage |
|-------|-------------|-----|-----|-------|
| Canvas (page bg) | `--rgb-canvas` | `244 244 245` | `#f4f4f5` | Main page background |
| Surface (card/panel bg) | `--rgb-surface` | `255 255 255` | `#ffffff` | Cards, panels, modals, track rows |
| Elevated (hover/active) | `--rgb-elevated` | `255 255 255` | `#ffffff` | Hovered rows, active buttons |
| Inset (input/inner) | `--rgb-inset` | `236 236 240` | `#ececf0` | Input fields, inner borders |
| Hairline (subtle divider) | `--rgb-hairline` | `228 228 231` | `#e4e4e7` | Dividers, subtle borders |
| Text primary | `--rgb-text-primary` | `17 17 20` | `#111114` | Headings, main labels |
| Text secondary | `--rgb-text-secondary` | `82 82 91` | `#52525b` | Captions, metadata |
| Text muted | `--rgb-text-muted` | `113 113 122` | `#71717a` | Disabled text, placeholders |

### 2.3 Border, Shadow & Signal Tokens

| Token | CSS Variable | Dark Value | Light Value | Usage |
|-------|-------------|------------|-------------|-------|
| Border subtle | `--color-border-subtle` | `rgba(255,255,255,0.06)` | `rgba(9,9,11,0.08)` | Card borders, track dividers |
| Border default | `--color-border-default` | `rgba(255,255,255,0.11)` | `rgba(9,9,11,0.13)` | Default component borders |
| Border strong | `--color-border-strong` | `rgba(255,255,255,0.20)` | `rgba(9,9,11,0.24)` | Active/focused borders |
| Hover fill | `--color-hover-fill` | `rgba(255,255,255,0.04)` | `rgba(9,9,11,0.04)` | Hovered row fill |
| Active fill | `--color-active-fill` | `rgba(255,255,255,0.075)` | `rgba(9,9,11,0.075)` | Active/pressed row fill |
| Shadow panel | `--shadow-panel` | `none` | `0 1px 2px rgba(9,9,11,0.04)` | Cards, panels |
| Shadow elevated | `--shadow-elevated` | `0 2px 6px rgba(0,0,0,0.4)...` | `0 1px 2px rgba(9,9,11,0.06)...` | Modals, dropdowns |

**Status signals:** ok (green), warn (amber), err (red), info (blue) — each with bg/border variants in both themes.

### 2.4 Accent Tokens (6 User-Selectable Palettes)

| Accent | Dark Hex | Light Hex | Dark FG | Light FG | Usage |
|--------|----------|-----------|---------|----------|-------|
| Blue | `#3b82f6` | `#2563eb` | `#ffffff` | `#ffffff` | Default primary accent |
| Indigo | `#6366f1` | `#4f46e5` | `#ffffff` | `#ffffff` | Primary accent |
| Emerald | `#10b981` | `#047857` | `#09090b` | `#ffffff` | Primary accent |
| Violet | `#8b5cf6` | `#7c3aed` | `#ffffff` | `#ffffff` | Primary accent |
| Rose | `#f43f5e` | `#e11d48` | `#ffffff` | `#ffffff` | Primary accent |
| Amber | `#f59e0b` | `#b45309` | `#09090b` | `#ffffff` | Primary accent |

Each accent has `--rgb-accent`, `--rgb-accent-hover`, `--rgb-accent-soft`, `--color-accent`, `--color-accent-hover`, `--color-accent-soft`, `--color-accent-fg`.

---

## 3. Typography

| Token | Value | Usage |
|-------|-------|-------|
| Sans (UI) | Inter, system-ui, -apple-system, BlinkMacSystemFont, Segoe UI, Roboto, sans-serif | All UI text |
| Mono (code/timestamps) | JetBrains Mono, ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace | Bitrates, timestamps, durations, file paths |
| Base scale | 14px / 16px / 18px / 20px / 24px / 32px | Body, labels, headings |
| Font weight | 400 (regular), 500 (medium), 600 (semibold) | UI hierarchy |
| Line height | 1.5 (body), 1.25 (headings) | Readability |

---

## 4. Geometry, Control Heights & Motion

| Token | CSS Variable | Value | Usage |
|-------|-------------|-------|-------|
| Radius sm | `--radius-sm` | `0.375rem` (6px) | Buttons, badges, small pills |
| Radius md | `--radius-md` | `0.625rem` (10px) | Cards, panels, modals |
| Radius lg | `--radius-lg` | `0.875rem` (14px) | Large containers |
| Control height sm | `--control-h-sm` | `2rem` (32px) | Small buttons, inputs |
| Control height md | `--control-h-md` | `2.25rem` (36px) | Default buttons, inputs |
| Control height touch | `--control-h-touch` | `2.75rem` (44px) | Mobile touch targets |
| Motion fast | `--motion-fast` | `140ms` | Hover/active transitions |
| Motion sheet | `--motion-sheet` | `220ms` | Sheet/modal open/close |
| Ease UI | `--ease-ui` | `cubic-bezier(0.2, 0, 0, 1)` | Standard UI easing |
| Ease sheet | `--ease-sheet` | `cubic-bezier(0.22, 1, 0.36, 1)` | Sheet/slide easing |

---

## 5. Spacing Scale (8px rhythm)

| Token | Value | Usage |
|-------|-------|-------|
| space-1 | 4px | Tight gaps (icon + text) |
| space-2 | 8px | Component internal padding |
| space-3 | 12px | Small section gaps |
| space-4 | 16px | Standard padding, card gaps |
| space-5 | 20px | Section spacing |
| space-6 | 24px | Large section gaps |
| space-8 | 32px | Page-level spacing |
| space-10 | 40px | Major section separation |
| space-12 | 48px | Hero / major block gaps |

---

## 6. Component Specifications

### Buttons
| Variant | Surface | Text | Border | Hover | Usage |
|---------|---------|------|--------|-------|-------|
| Primary | `--color-accent` | `--color-accent-fg` | transparent | `--color-accent-hover` | Primary CTAs |
| Secondary | `--color-surface` | `--color-text-primary` | `--color-border-default` | `--color-hover-fill` | Secondary actions |
| Ghost | transparent | `--color-text-secondary` | transparent | `--color-hover-fill` | Tertiary actions |
| Danger | `--color-status-err-bg` | `--color-status-err` | `--color-status-err-border` | `--color-status-err` | Delete/remove |

- Min-height: `--control-h-md` (36px), touch: `--control-h-touch` (44px)
- Focus-visible: 2px ring `--color-accent` at 0.6 opacity, outline-offset 2px
- All clickable elements: `cursor-pointer`

### Track Rows (File Editor)
- Container: surface bg, border-default, rounded ui-md, px-4 py-3
- Hover: `--color-hover-fill` background
- Selected: `--color-active-fill` background, accent left border
- Minimum touch target: 44×44px for interactive rows

### Inputs & Selects
- bg: `--color-inset`, text: `--color-text-primary`, border: `--color-border-default`, rounded ui-sm
- Focus: border `--color-accent`, ring `--color-accent` at 0.2 opacity
- Every input must have a visible `<label>`, never placeholder-only

### Modals / Sheets (`.ui-sheet`)
- bg: `--color-elevated`, border: `--color-border-default`, rounded ui-lg, shadow elevated
- Must have visible close button + escape key support
- Scrim: `bg-black/50` behind modal

### Toasts
- bg: `--color-surface`, border: `--color-border-default`, shadow elevated
- Progress bar for auto-dismiss
- Success/Error/Destructive color variants

### Table Actions Column
- Width: `--table-actions-col-w` (5.5rem)
- Job badge: min-h `--job-badge-min-h`, min-w `--job-badge-min-w`, radius 9999px

---

## 7. Icon System

| Rule | Standard |
|------|----------|
| No emoji as icons | Use SVG (Heroicons / Lucide / Phosphor) |
| Icon size tokens | icon-sm (16px), icon-md (24px), icon-lg (32px) |
| Icon-only buttons | Minimum 44×44px touch target, `aria-label` or visible text |
| Decorative icons | Hidden from screen readers (`aria-hidden="true"`) |
| Stroke consistency | Consistent stroke width within same visual layer |
| Filled vs outline | One icon style per hierarchy level |

### Known issues to fix
- `index.html:6937` uses `📁` emoji — replace with SVG folder icon

---

## 8. Interaction Rules

| Rule | Standard |
|------|----------|
| Touch targets | Minimum 44×44px (iOS) / 48×48dp (Android); web WCAG 2.2: 24×24 CSS px minimum |
| Hover states | Smooth transitions 150–300ms, `cursor-pointer` on all clickable elements |
| Focus states | Visible focus ring for keyboard navigation |
| Reduced motion | Respect `prefers-reduced-motion`; disable non-essential animations |
| Loading feedback | Show spinner/skeleton for operations >300ms |
| Error feedback | Inline error message near field + summary banner (not just red border) |
| Icon buttons | Must expose accessible label; decorative icons hidden from screen readers |
| Gestures | No gesture-only core actions; always provide visible button alternative |

---

## 9. Tailwind Token Mapping (`tailwind.config.js`)

| Tailwind Class | CSS Variable | Status |
|---------------|-------------|--------|
| `bg-canvas` | `rgb(var(--rgb-canvas))` | ✓ Aligned |
| `bg-surface` | `rgb(var(--rgb-surface))` | ✓ Aligned |
| `bg-elevated` | `rgb(var(--rgb-elevated))` | ✓ Aligned |
| `bg-inset` | `rgb(var(--rgb-inset))` | ✓ Aligned |
| `text-ink-primary` | `rgb(var(--rgb-text-primary))` | ✓ Aligned |
| `text-ink-secondary` | `rgb(var(--rgb-text-secondary))` | ✓ Aligned |
| `text-ink-muted` | `rgb(var(--rgb-text-muted))` | ✓ Aligned |
| `accent.DEFAULT` | `rgb(var(--rgb-accent))` | ✓ Aligned |
| `accent.hover` | `rgb(var(--rgb-accent-hover))` | ✓ Aligned |
| `accent.soft` | `rgb(var(--rgb-accent-soft))` | ✓ Aligned |
| `border.subtle` | `var(--color-border-subtle)` | ✓ Aligned |
| `border.default` | `var(--color-border-default)` | ✓ Aligned |
| `border.strong` | `var(--color-border-strong)` | ✓ Aligned |
| `shadow.panel` | `var(--shadow-panel)` | ✓ Aligned |
| `shadow.elevated` | `var(--shadow-elevated)` | ✓ Aligned |
| `radius.ui-sm` | `var(--radius-sm)` | ✓ Aligned |
| `radius.ui-md` | `var(--radius-md)` | ✓ Aligned |
| `radius.ui-lg` | `var(--radius-lg)` | ✓ Aligned |

---

## 10. Pre-Delivery Checklist

- [ ] No emojis as icons (use SVG: Heroicons / Lucide)
- [ ] `cursor-pointer` on all clickable elements
- [ ] Hover states with smooth transitions (150–300ms)
- [ ] Light mode: text contrast 4.5:1 minimum
- [ ] Dark mode: text contrast 4.5:1 minimum
- [ ] Focus states visible for keyboard nav
- [ ] `prefers-reduced-motion` respected
- [ ] Responsive: 375px, 768px, 1024px, 1440px
- [ ] Touch targets ≥ 44×44px
- [ ] All inputs have visible labels
- [ ] Error states show inline message + summary
- [ ] Loading states for async operations >300ms

---

## 11. Phase 0 Completion Criteria

- [x] `design-system/MASTER.md` aligned with `frontend/input.css` CSS variables
- [x] `tailwind.config.js` token mapping verified against CSS variables
- [x] Icon system rules documented; emoji usage identified
- [ ] All emoji replaced with SVG icons
- [ ] Design system committed as single source of truth
