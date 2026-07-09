# Live Data Simulation Patterns

Simulate real-time data on static landing pages using vanilla JS intervals.

## Pattern 1: Transaction Feed
```javascript
setInterval(() => {
  const tx = document.createElement('div');
  tx.className = 'tx-entry';
  tx.innerHTML = `<span>${randomCountry}</span><span>${randomPg}</span><span>${randomAmount}</span>`;
  feed.insertBefore(tx, anchor);        // insert at top
  if (feed.children > 5) feed.lastChild.remove();  // keep max 5
}, 3000);
```

## Pattern 2: Live Counter
```javascript
setInterval(() => {
  let n = parseInt(el.textContent.replace(/,/g, '')) || 1000;
  n += random(-3, 7);                   // small jitter
  el.textContent = n.toLocaleString();  // format with commas
}, 3000);
```

## Pattern 3: Animated Chart Bars
```javascript
setInterval(() => {
  bars.forEach(bar => {
    bar.style.height = (20 + Math.random()*80) + '%';
  });
}, 4000);
```

## Pattern 4: Active Country Counter
```javascript
setInterval(() => {
  let n = parseInt(el.textContent) || 12;
  n += Math.random() > 0.7 ? 1 : 0;    // occasionally increment
  if (n > 18) n = 12;                   // reset ceiling
  el.textContent = n;
}, 5000);
```

## Data Pools
Always define reusable pools for randomized data:
```javascript
const countries = ['🇰🇷', '🇺🇸', '🇯🇵', '🇩🇪', '🇬🇧', '🇸🇬'];
const pgs = { '🇰🇷': '토스페이', '🇺🇸': 'Stripe' };
const amounts = { '🇰🇷': ['₩12,000','₩45,000'], '🇺🇸': ['$49.00','$129.00'] };
const statuses = ['success','success','success','success','pending'];  // bias toward success
```
