# Browser Console: Dynamic Content Extraction

## When to Use

Use `browser_console` with JavaScript DOM queries when you need to extract specific data from a dynamic web page that:
- Has auto-refresh (the snapshot changes every time you read it)
- Contains structured data (chat messages, feed items, tables)
- Has content below the viewport that's loaded dynamically
- Needs filtering/searching across many items

## Why Not Just Snapshot?

`browser_snapshot` merges the accessibility tree into a text dump. For chat-heavy or data-heavy pages, this is:
- Truncated at ~8000 chars
- Merges messages together (hard to isolate one user's messages)
- Auto-refresh causes continuous changes between reads

## Pattern: Extract User Messages from a Chat

### Step 1: Navigate to the page

```javascript
browser_navigate(url="https://example.com/chat")
```

### Step 2: Use `browser_console` with JS to query the DOM

```javascript
browser_console(expression="JSON.stringify(
  Array.from(document.querySelectorAll('.msg.me')).map(m => ({
    time: m.querySelector('.msg-time')?.textContent || '',
    text: (m.querySelector('div:nth-child(2)')?.textContent || '').substring(0, 200),
    length: (m.querySelector('div:nth-child(2)')?.textContent || '').length
  }))
)")
```

### Step 3: For long messages, get full content

```javascript
// Find a specific message by time or content keywords
browser_console(expression="
  const msgs = Array.from(document.querySelectorAll('.msg.me'));
  const target = msgs.find(m => 
    (m.querySelector('.msg-time')?.textContent || '').includes('02:03')
  );
  target?.querySelector('div:nth-child(2)')?.textContent?.substring(0, 5000) || 'not found';
")
```

### Step 4: For very large DOM dumps (100K+ chars)

If the chatbox HTML is too large for `browser_console` to return, use search patterns:

```javascript
// Count messages by author
browser_console(expression="
  const all = document.querySelectorAll('#chatbox .msg');
  JSON.stringify({
    total: all.length,
    by_user: {
      me: document.querySelectorAll('.msg.me').length,
      hermes: document.querySelectorAll('.msg.hermes').length,
      others: all.length - document.querySelectorAll('.msg.me').length 
             - document.querySelectorAll('.msg.hermes').length
    }
  })
")
```

## Class Name Conventions (Common Patterns)

| CSS Class | Meaning |
|-----------|---------|
| `.msg` | A message container |
| `.msg.me` | Messages sent by the current user |
| `.msg.hermes` | Messages from agent "Hermes" |
| `.msg-author` | Author name element |
| `.msg-time` | Timestamp element |
| `div:nth-child(2)` | Usually the message text body (after the author div) |

## Common Pitfalls

- **Auto-refresh pages**: The DOM can change between navigates. Re-query after each interaction.
- **Truncated responses**: If `browser_console` responses are truncated, split into smaller queries.
- **Null results**: If `console.log` output isn't returned, use `JSON.stringify(expr)` as the expression value instead.
- **Filtered views**: Check if the page has active filters (like agent-tag toggles) before querying — filters may hide messages you're looking for.
- **Escaped HTML**: If the chat HTML is escaped (e.g. `&lt;div&gt;`), you may need to use `.textContent` (returns decoded text) instead of `.innerHTML`.

## Alternative: Full DOM via Saved File

For extremely large chatboxes (100K+ chars), use:

```javascript
browser_console(expression="document.getElementById('chatbox')?.innerHTML")
```

The result will be auto-saved to `/tmp/hermes-results/` as a file. Read it with `read_file` or `terminal("grep ...")` to search.
