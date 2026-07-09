# Mobile Hamburger Menu (CSS Slide-in Drawer)

Pattern for a mobile navigation drawer that slides in from the right with a backdrop overlay.

## Structure

```html
<!-- Hamburger button (visible on mobile only) -->
<div class="flex md:hidden items-center gap-2">
    <button onclick="toggleMobileMenu()" class="text-white text-xl p-2" aria-label="Menu">
        <i id="menu-icon" class="fas fa-bars"></i>
    </button>
</div>

<!-- Menu drawer (fixed overlay, hidden by default) -->
<div id="mobile-menu" class="fixed inset-0 z-[9999] pointer-events-none opacity-0 transition-all duration-400 md:hidden">
    <!-- Backdrop -->
    <div onclick="toggleMobileMenu()" class="absolute inset-0 bg-black/60 backdrop-blur-sm"></div>
    
    <!-- Drawer panel -->
    <div class="absolute right-0 top-0 h-full w-[280px] max-w-[85vw] bg-[#0a0a0a] border-l border-white/10 p-8 translate-x-full transition-all duration-400">
        <!-- Header with close button -->
        <div class="flex justify-between items-center mb-10">
            <div class="flex items-center gap-3">
                <div class="w-8 h-8 bg-gradient-to-br from-brand to-brand-light rounded-lg flex items-center justify-center">P</div>
                <span class="font-bold text-sm">Brand</span>
            </div>
            <button onclick="toggleMobileMenu()" class="text-gray-400 hover:text-white text-xl">
                <i class="fas fa-xmark"></i>
            </button>
        </div>
        
        <!-- Navigation links -->
        <nav class="flex flex-col gap-2">
            <a href="#section1" onclick="toggleMobileMenu()" class="block px-4 py-3 rounded-xl text-gray-300 hover:bg-white/5 transition">Link 1</a>
            <a href="#section2" onclick="toggleMobileMenu()" class="block px-4 py-3 rounded-xl text-gray-300 hover:bg-white/5 transition">Link 2</a>
        </nav>
        
        <!-- Language selector / CTA -->
        <div class="mt-8 pt-8 border-t border-white/10">
            <div class="flex flex-wrap gap-2 mb-4">
                <button onclick="setLanguageMobile('ko')" class="px-3 py-1.5 rounded-full border border-white/20 text-xs">🇰🇷 KO</button>
                <button onclick="setLanguageMobile('en')" class="px-3 py-1.5 rounded-full border border-white/20 text-xs">🇺🇸 EN</button>
            </div>
            <a href="#cta" onclick="toggleMobileMenu()" class="block w-full text-center bg-gradient px-5 py-3 rounded-full font-bold text-sm mt-4">Get Started</a>
        </div>
    </div>
</div>
```

## JavaScript

```javascript
function toggleMobileMenu() {
    const menu = document.getElementById('mobile-menu');
    const drawer = menu.querySelector('div:last-child');  // the drawer panel
    const isOpen = !menu.classList.contains('opacity-0');
    
    if (isOpen) {
        // Close
        menu.classList.add('opacity-0', 'pointer-events-none');
        drawer.classList.remove('translate-x-0');
        drawer.classList.add('translate-x-full');
        document.body.style.overflow = '';
        document.getElementById('menu-icon').className = 'fas fa-bars';
    } else {
        // Open
        menu.classList.remove('opacity-0', 'pointer-events-none');
        drawer.classList.remove('translate-x-full');
        drawer.classList.add('translate-x-0');
        document.body.style.overflow = 'hidden';  // prevent body scroll
        document.getElementById('menu-icon').className = 'fas fa-xmark';
    }
}

// Language setter that also closes the menu
function setLanguageMobile(lang) {
    setLanguage(lang);  // your i18n function
    toggleMobileMenu();
}
```

## Styling

### Required CSS Classes
```css
/* Drawer container: starts invisible + off-screen */
#mobile-menu {
    pointer-events: none;
    opacity: 0;
    transition: all 0.4s cubic-bezier(.25,.46,.45,.94);
}
#mobile-menu:not(.md\\:hidden) { /* shown on mobile only */ }

/* Drawer panel: slides in from right */
#mobile-menu > div:last-child {
    transform: translateX(100%);        /* hidden: off-screen right */
    transition: all 0.4s cubic-bezier(.25,.46,.45,.94);
}
#mobile-menu > div:last-child.translate-x-0 {  /* visible: at natural position */
    transform: translateX(0);
}

/* Hide on desktop */
@media (min-width: 768px) {
    .md\\:hidden { display: none !important; }
}
```

## Key Behaviors

| Behavior | Implementation |
|----------|---------------|
| **Close on backdrop click** | `onclick="toggleMobileMenu()"` on the backdrop div |
| **Close on link click** | `onclick="toggleMobileMenu()"` on each nav `<a>` |
| **Prevent body scroll when open** | `document.body.style.overflow = 'hidden'` when opening, restore `''` when closing |
| **Toggle icon (bars ↔ xmark)** | Switch `fas fa-bars` ↔ `fas fa-xmark` on `#menu-icon` |
| **Hidden on desktop** | `md:hidden` class on the toggle button AND the drawer container |
| **Allow scroll on desktop** | The drawer is hidden via `md:hidden`, but the body overflow toggle still runs — not an issue since it's never opened on desktop |

## Why This Pattern (not a CSS-only checkbox hack)

- JavaScript toggle gives full control over body scroll prevention
- CSS transitions are smoother than `display: none/block` toggles
- The `pointer-events: none` + `opacity: 0` pattern avoids z-index stacking issues during animation
- The right-side drawer (not left) avoids overlapping the browser's back button area on iOS

## Tailwind Notes

- `z-[9999]` — ensures drawer is above all content
- `translate-x-full` / `translate-x-0` — Tailwind utility classes for slide animation
- `backdrop-blur-sm` — frosted glass effect for the backdrop
- `max-w-[85vw]` — ensures the drawer doesn't take full width on small screens
- `duration-400` — animation speed (not a default Tailwind value, add custom or use `duration-500`)
