# Embeds Reference

## Embed Syntax

Use `!` prefix with wikilinks to embed content:

| Syntax | Description |
|--------|-------------|
| `![[Note Name]]` | Embed full note |
| `![[Note Name#Heading]]` | Embed heading section |
| `![[Note Name#^block-id]]` | Embed specific block |
| `![[image.png]]` | Embed image |
| `![[image.png|300]]` | Embed image with width |
| `![[audio.mp3]]` | Embed audio player |
| `![[video.mp4]]` | Embed video player |
| `![[document.pdf]]` | Embed PDF |
| `![[document.pdf#page=3]]` | Embed PDF at page |

## External Images

```markdown
![alt text](https://example.com/image.png)
![alt text|300](https://example.com/image.png)
```

## Search Embeds

```markdown
![[search query]]
```

This renders a search results preview for the given query.

## YouTube Embeds

```markdown
![[https://www.youtube.com/watch?v=VIDEO_ID]]
```

## Note Transclusion

Embedding a note (`![[Note Name]]`) displays its content inline. The embedded content is read-only — editing must be done in the original file. Changes to the original are reflected across all embeds.