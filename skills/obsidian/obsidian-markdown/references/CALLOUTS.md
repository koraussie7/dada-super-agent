# Callouts Reference

## Full List of Callout Types

| Callout Type | Aliases | Default Color |
|-------------|---------|---------------|
| `note` | `seealso` | Blue |
| `abstract` | `summary`, `tldr` | Teal |
| `info` | `todo` | Blue |
| `tip` | `hint`, `important` | Green |
| `success` | `check`, `done` | Green |
| `question` | `help`, `faq` | Teal |
| `warning` | `caution`, `attention` | Orange |
| `failure` | `fail`, `missing` | Red |
| `danger` | `error` | Red |
| `bug` | - | Red |
| `example` | `snippet` | Purple |
| `quote` | `cite` | Gray |

## Syntax

```markdown
> [!note]
> Content here.
```

## Custom Title

```markdown
> [!warning] Custom Title Here
> Content.
```

## Foldable Callouts

```markdown
> [!faq]- Collapsed by default
> Content hidden until expanded.

> [!faq]+ Expanded by default
> Content visible.
```

## Nested Callouts

```markdown
> [!question] Can callouts be nested?
> > [!todo] Yes!
> > They can nest arbitrarily.
> > > [!example] Deep nesting
> > > Works at any depth.
```

## Custom CSS

To style a specific callout, add a `cssclasses` property:

```yaml
---
cssclasses:
  - custom-callout
---
```

Then in your CSS snippet:

```css
.callout[data-callout="custom"] {
  --callout-color: 123, 45, 67;
}
```

## Multi-line Content

```markdown
> [!example] Multi-line
> First line.
> Second line.
>
> Paragraph break.
>
> - List item
> - Another item
> ```bash
> echo "code blocks work too"
> ```
```