"""Generates every page of claudeseo.co.uk (SEO Agent) into a Vite src dir."""
import html
import json
import os
import re
import struct
import sys

SRC = sys.argv[1]
SITE = "https://claudeseo.co.uk"
BRAND = "SEO Agent"
PRICE = "£9.99 a month"  # Pro subscription, in plain text for titles and meta descriptions
# Pro is a subscription (since 2026-12): monthly or yearly through Polar. US visitors see dollars (main.js).
PRO_MONTHLY, PRO_MONTHLY_USD = "£9.99", "$9.99"
PRO_YEARLY, PRO_YEARLY_USD = "£99", "$99"

# ---------------------------------------------------------------- reduced Pro price
# Every setting for a reduced Pro price lives here. Set "enabled" to False and rebuild to go back to
# PRICE everywhere, with no trace of the reduction.
#
# Two modes:
# - Dated event (e.g. Black Friday 2026): set name, ends_at and the ends_* fields. Adds the banner
#   on every page and the event FAQs, and each sale element is written next to its normal-price
#   twin; a script in the <head> swaps them once ends_at has passed, so the site reverts on time
#   even before the rebuild.
# - Open-ended (since 2026-12-04): name and ends_at are None. The reduced price shows against the
#   struck-through normal price, with no banner, no end date and no expiry script.
SALE = {
    "enabled": False,  # off since Pro became a subscription; the helpers stay for future offers
    "name": None,  # e.g. "Black Friday"
    "ends_at": None,  # e.g. "2026-11-30T23:59:59Z" (11:59pm UK time)
    "ends_time": None,  # e.g. "11:59pm"; shown in the visitor's own zone to US visitors (main.js)
    "ends_date": None,  # e.g. "Monday 30 November"
    "ends_year": None,  # e.g. "2026"
    "valid_until": None,  # schema.org priceValidUntil, e.g. "2026-11-30"
    "normal_price": PRICE,
    "sale_price": "£9.99",
    "sale_amount": "9.99",  # schema.org price, in GBP
    # US visitors (a US time zone, or ?currency=usd) see dollars, as Polar charges them in dollars.
    "normal_price_usd": "$49.99",
    "sale_price_usd": "$9.99",
}


def money(gbp, usd):
    """A sale price that main.js shows in dollars to US visitors."""
    return f'<span data-usd="{usd}">{gbp}</span>'


def monthly():
    return money(PRO_MONTHLY, PRO_MONTHLY_USD)


def yearly():
    return money(PRO_YEARLY, PRO_YEARLY_USD)


def sub_price():
    """'£9.99 a month', inside a sentence."""
    return f"{monthly()} a month"


def sub_both():
    """'£9.99 a month or £99 a year', inside a sentence."""
    return f"{monthly()} a month or {yearly()} a year"


def sale_price():
    return money(SALE["sale_price"], SALE["sale_price_usd"])


def was_price(gbp=None):
    return money(gbp or SALE["normal_price"], SALE["normal_price_usd"])


def sale_vat():
    return '<span data-usd="plus any sales tax">VAT included</span>'


def sale_time():
    return f'<span data-sale-time="{SALE["ends_at"]}">{SALE["ends_time"]}</span>'


def twin(sale_html, normal_html, tag="span", cls=""):
    """Sale copy, followed by its normal-price version for after the end time.
    With the sale off, only the normal version is written; with no end time, only the sale version."""
    if not SALE["enabled"]:
        return normal_html
    c = f' class="{cls}"' if cls else ""
    if not SALE["ends_at"]:
        # Always wrapped: inside a flex button, bare text and a price span lose the space between them.
        return f"<{tag}{c}>{sale_html}</{tag}>"
    out = f"<{tag} data-sale{c}>{sale_html}</{tag}>"
    if normal_html:
        out += f"<{tag} data-sale-off{c}>{normal_html}</{tag}>"
    return out


def pro_price():
    """The current Pro price, inside a sentence."""
    return sub_price()


def struck_price(was_cls="", now_cls="", was=None):
    """'Was £50, now £9.99' as <s>£50</s> £9.99, with the words for screen readers."""
    wc = f' class="{was_cls}"' if was_cls else ""
    now = f'<span class="{now_cls}">{sale_price()}</span>' if now_cls else sale_price()
    return f'<s{wc}><span class="sr-only">Was </span>{was_price(was)}</s><span class="sr-only">, now</span> {now}'


def get_pro_label(normal):
    return twin(f"Get Pro for {sale_price()}", normal)


SALE_LINE = (
    f'{SALE["name"]} price. One-time payment, {sale_vat()}. Ends {sale_time()} on {SALE["ends_date"]} {SALE["ends_year"]}.'
    if SALE["name"] and SALE["ends_at"]
    else f"One-time payment, {sale_vat()}, with no subscription."
)

SALE_FAQ = [
    (
        f'Is the {SALE["name"]} version the full SEO Agent Pro?',
        f"Yes. It is exactly the same Pro licence we sell for {was_price()}, with the same commands, updates, activations and refund policy. Only the price is different.",
        True,
    ),
    (
        f'When does the {SALE["name"]} offer end?',
        f'At {SALE["ends_time"]} UK time on {SALE["ends_date"]} {SALE["ends_year"]}. After that, Pro goes back to {was_price()}.',
        True,
    ),
] if SALE["enabled"] and SALE["name"] else []


def sale_head():
    """CSS and script that swap sale copy for normal prices once the sale ends."""
    if not SALE["enabled"] or not SALE["ends_at"]:
        return ""
    return (
        "<style>html:not(.sale-over) [data-sale-off],html.sale-over [data-sale]{display:none!important}</style>\n    "
        f'<script>(function(){{var h=document.documentElement,t=Date.parse("{SALE["ends_at"]}")-Date.now();'
        'if(t<=0)h.classList.add("sale-over");else if(t<864e5)setTimeout(function(){h.classList.add("sale-over")},t)})()</script>\n    '
    )


def sale_banner():
    if not SALE["enabled"] or not SALE["name"]:
        return ""
    return f"""<div data-sale class="border-b border-white/10 bg-[#1C1917] text-white">
      <p class="mx-auto max-w-5xl px-6 py-2 text-center text-[13px] leading-5 sm:text-sm">{SALE["name"]}: SEO Agent Pro for <b class="font-semibold text-[#FF6A3D]">{sale_price()}</b>, normally {was_price()}. Ends {sale_time()} on {SALE["ends_date"]}. <a href="/pricing/" class="ml-1 font-medium whitespace-nowrap text-white underline decoration-[#FF6A3D] decoration-2 underline-offset-4 transition-colors hover:text-[#FF6A3D] {FOCUS}">Get Pro for {sale_price()}</a></p>
    </div>
    """
CHECKOUT_URL = "https://buy.polar.sh/polar_cl_JdiBzSZj6iIbVfehNXGiUf8QOsebPI4udKCJE1NYKsr"  # Pro Monthly checkout link from Polar
CHECKOUT_YEARLY_URL = "https://buy.polar.sh/polar_cl_JGLsWUWBiTQW9DSJ6rW4Twk1qVcmCOA0BAZYI2NvOCA"  # Pro Yearly checkout link from Polar
SUPPORT_EMAIL = "dan@claudeseo.co.uk"
LITE_REPO = "https://github.com/DlowSEO/seo-agent-lite"
LITE_SLUG = "DlowSEO/seo-agent-lite"
PRO_SLUG = "DlowSEO/claudeseo"  # public plugin marketplace for the subscription
PRO_PLUGIN_ID = "seo-agent-pro@claudeseo"
REPO = LITE_REPO
UPDATED = "2026-10-05"

e = html.escape

H2 = "prompt mb-6 font-mono text-sm text-stone-600 dark:text-stone-400"
EYEBROW = "prompt font-mono text-sm text-stone-600 dark:text-stone-400"
# Serif display headline for section titles.
H_SECTION = "font-display text-4xl leading-[1.1] font-normal tracking-[-0.01em] text-balance text-stone-950 sm:text-5xl dark:text-white"
P = "text-stone-600 dark:text-stone-400"
PRE = "overflow-x-auto rounded-xl bg-stone-900 p-5 text-sm text-stone-100 dark:bg-black"
CARD = "rounded-xl border border-stone-200 bg-white p-5 dark:border-stone-800 dark:bg-stone-900"
LINK = "font-medium text-stone-900 underline decoration-stone-300 underline-offset-4 transition-colors hover:decoration-stone-900 dark:text-white dark:decoration-stone-600 dark:hover:decoration-white"

GITHUB_SVG = (
    '<svg class="h-4 w-4" viewBox="0 0 16 16" fill="currentColor" aria-hidden="true">'
    '<path d="M8 0C3.58 0 0 3.58 0 8c0 3.54 2.29 6.53 5.47 7.59.4.07.55-.17.55-.38 0-.19-.01-.82-.01-1.49-2.01.37-2.53-.49-2.69-.94-.09-.23-.48-.94-.82-1.13-.28-.15-.68-.52-.01-.53.63-.01 1.08.58 1.23.82.72 1.21 1.87.87 2.33.66.07-.52.28-.87.51-1.07-1.78-.2-3.64-.89-3.64-3.95 0-.87.31-1.59.82-2.15-.08-.2-.36-1.02.08-2.12 0 0 .67-.21 2.2.82.64-.18 1.32-.27 2-.27.68 0 1.36.09 2 .27 1.53-1.04 2.2-.82 2.2-.82.44 1.1.16 1.92.08 2.12.51.56.82 1.27.82 2.15 0 3.07-1.87 3.75-3.65 3.95.29.25.54.73.54 1.48 0 1.07-.01 1.93-.01 2.2 0 .21.15.46.55.38A8.01 8.01 0 0 0 16 8c0-4.42-3.58-8-8-8Z"/></svg>'
)

WHATSAPP_SVG = '<svg class="h-7 w-7" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M17.472 14.382c-.297-.149-1.758-.867-2.03-.967-.273-.099-.471-.148-.67.15-.197.297-.767.966-.94 1.164-.173.199-.347.223-.644.075-.297-.15-1.255-.463-2.39-1.475-.883-.788-1.48-1.761-1.653-2.059-.173-.297-.018-.458.13-.606.134-.133.298-.347.446-.52.149-.174.198-.298.298-.497.099-.198.05-.371-.025-.52-.075-.149-.669-1.612-.916-2.207-.242-.579-.487-.5-.669-.51-.173-.008-.371-.01-.57-.01-.198 0-.52.074-.792.372-.272.297-1.04 1.016-1.04 2.479 0 1.462 1.065 2.875 1.213 3.074.149.198 2.096 3.2 5.077 4.487.709.306 1.262.489 1.694.625.712.227 1.36.195 1.871.118.571-.085 1.758-.719 2.006-1.413.248-.694.248-1.289.173-1.413-.074-.124-.272-.198-.57-.347m-5.421 7.403h-.004a9.87 9.87 0 01-5.031-1.378l-.361-.214-3.741.982.998-3.648-.235-.374a9.86 9.86 0 01-1.51-5.26c.001-5.45 4.436-9.884 9.888-9.884 2.64 0 5.122 1.03 6.988 2.898a9.825 9.825 0 012.893 6.994c-.003 5.45-4.437 9.884-9.885 9.884m8.413-18.297A11.815 11.815 0 0012.05 0C5.495 0 .16 5.335.157 11.892c0 2.096.547 4.142 1.588 5.945L.057 24l6.305-1.654a11.882 11.882 0 005.683 1.448h.005c6.554 0 11.89-5.335 11.893-11.893a11.821 11.821 0 00-3.48-8.413Z"/></svg>'

# Floating WhatsApp button. The number is assembled in main.js on click, so it never appears in the HTML.
# It starts tucked away on phones (is-tucked) and main.js shows it once no primary button is on screen.
WHATSAPP_BTN = (
    '<button type="button" id="wa-chat" aria-label="Message us on WhatsApp" title="Message us on WhatsApp" '
    'class="is-tucked fixed right-4 bottom-4 z-50 hidden h-12 w-12 cursor-pointer items-center justify-center rounded-full bg-[#25D366] text-white shadow-lg shadow-black/20 transition-colors hover:bg-[#1ebe5b] focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#25D366] md:right-5 md:bottom-5 md:h-14 md:w-14 [.js_&]:flex">'
    f'{WHATSAPP_SVG.replace("h-7 w-7", "h-6 w-6 md:h-7 md:w-7")}</button>'
)

NAVLINK = "text-sm transition-colors"
FOCUS = "focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ember-500"
BTN = f'class="inline-flex h-11 items-center justify-center rounded-lg bg-ember-500 px-5 text-sm font-medium text-stone-950 transition-[background-color,transform] duration-150 hover:bg-ember-400 active:scale-[0.98] {FOCUS}" data-cta'
BTN2 = f'class="inline-flex h-11 items-center justify-center rounded-lg border border-stone-300 bg-white px-5 text-sm font-medium text-stone-900 transition-[background-color,border-color,transform] duration-150 hover:border-stone-400 hover:bg-stone-50 active:scale-[0.98] {FOCUS} dark:border-white/10 dark:bg-stone-900 dark:text-stone-100 dark:hover:border-white/20 dark:hover:bg-stone-800"'
NAV_IDLE = "text-stone-600 hover:text-stone-900 dark:text-stone-400 dark:hover:text-white"
NAV_ON = "text-stone-900 dark:text-white"


MARK_SVG = (
    '<svg class="{cls} shrink-0" viewBox="0 0 64 64" aria-hidden="true">'
    '<rect width="64" height="64" rx="16" fill="#1C1917"/>'
    '<path d="M13 21 L24 32 L13 43" fill="none" stroke="#FF6A3D" stroke-width="6" stroke-linecap="round" stroke-linejoin="round"/>'
    '<rect x="31" y="35" width="6" height="11" rx="1.5" fill="#fff"/><rect x="40" y="27" width="6" height="19" rx="1.5" fill="#fff"/>'
    '<rect x="49" y="18" width="6" height="28" rx="1.5" fill="#fff"/></svg>'
)


ICON = 'class="{cls}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"'
SUN_SVG = '<svg ' + ICON + '><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2m-7.07-17.07 1.41 1.41m11.32 11.32 1.41 1.41M2 12h2m16 0h2M6.34 17.66l-1.41 1.41M19.07 4.93l-1.41 1.41"/></svg>'
MOON_SVG = '<svg ' + ICON + '><path d="M12 3a6 6 0 0 0 9 9 9 9 0 1 1-9-9Z"/></svg>'
SYSTEM_SVG = '<svg ' + ICON + '><rect width="20" height="14" x="2" y="3" rx="2"/><path d="M8 21h8m-4-4v4"/></svg>'


def theme_menu():
    """Light, Dark or System. main.js stores the choice; the head script applies it before paint."""
    items = "".join(
        f'<button type="button" data-theme-set="{v}" aria-pressed="false" class="flex min-h-11 w-full items-center gap-2.5 rounded-lg px-2.5 py-2 text-sm text-stone-700 transition-colors hover:bg-stone-100 aria-pressed:text-ember-700 dark:text-stone-300 dark:hover:bg-stone-800 dark:aria-pressed:text-ember-500">{icon.format(cls="h-4 w-4")}{label}</button>'
        for v, label, icon in [("light", "Light", SUN_SVG), ("dark", "Dark", MOON_SVG), ("system", "System", SYSTEM_SVG)]
    )
    return f"""<details class="theme-menu relative order-1 ml-auto hidden nav:order-none nav:ml-0 [.js_&]:block">
            <summary class="flex h-11 w-11 cursor-pointer list-none items-center justify-center rounded-lg text-stone-600 transition-colors hover:bg-stone-900/5 hover:text-stone-900 dark:text-stone-400 dark:hover:bg-white/10 dark:hover:text-white" aria-label="Colour theme" title="Colour theme">
              {SUN_SVG.format(cls="h-[18px] w-[18px] dark:hidden")}{MOON_SVG.format(cls="hidden h-[18px] w-[18px] dark:block")}
            </summary>
            <div class="absolute right-0 z-30 mt-3 w-40 rounded-xl border border-stone-200 bg-white p-1.5 shadow-[0_8px_24px_rgba(0,0,0,0.08)] dark:border-stone-800 dark:bg-stone-900">{items}</div>
          </details>"""


def header(active):
    def cls(href):
        return f"{NAVLINK} {NAV_ON if active.startswith(href) else NAV_IDLE}"

    def cur(href):
        return ' aria-current="page"' if active == href else ""

    # Phones: one full-width row per link, 44px high. Desktop: the inline row, with taller hit areas.
    item = "flex min-h-11 items-center nav:min-h-0 nav:py-2"

    def link(href, label):
        return f'<a href="{href}" class="{cls(href)} {item}"{cur(href)}>{label}</a>'

    items = "".join(
        f'<a href="/commands/{x["slug"]}/" class="block rounded-lg px-3 py-2 hover:bg-stone-100 dark:hover:bg-stone-800"{cur("/commands/" + x["slug"] + "/")}>'
        f'<span class="flex items-center justify-between gap-2 font-mono text-xs text-stone-900 dark:text-white">{e(x["cmd"])}{tier_tag(x, small=True)}</span>'
        f'<span class="block text-xs text-stone-600 dark:text-stone-400">{e(x["name"])}</span></a>'
        for x in COMMANDS
    )
    bars = '<svg class="nav-toggle-open h-5 w-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" aria-hidden="true"><path d="M4 7h16M4 12h16M4 17h16"/></svg>'
    cross = '<svg class="nav-toggle-close h-5 w-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" aria-hidden="true"><path d="m6 6 12 12M18 6 6 18"/></svg>'
    # Below the nav breakpoint the links collapse into a panel opened by the menu button (main.js). The wrapper is
    # display: contents on phones so the button, theme menu and Get Pro sit in the header bar itself.
    # Without JavaScript the button stays hidden and the links are simply listed.
    return f"""
      <header class="site-header relative z-20 flex flex-wrap items-center justify-between gap-x-2 py-2.5 nav:gap-4 nav:py-5">
        <a href="/" class="flex min-h-11 items-center gap-2 font-medium text-stone-900 dark:text-white">
          {MARK_SVG.format(cls="h-8 w-8 rounded-lg dark:ring-1 dark:ring-white/15")}
          <span>SEO Agent <span class="hidden text-xs font-normal text-stone-600 sm:inline dark:text-stone-400">for Claude Code</span></span>
        </a>
        <div class="contents nav:flex nav:flex-wrap nav:items-center nav:gap-x-5 nav:gap-y-3">
          <button type="button" id="nav-toggle" class="nav-toggle order-3 h-11 w-11 cursor-pointer items-center justify-center rounded-lg text-stone-700 transition-colors hover:bg-stone-900/5 dark:text-stone-300 dark:hover:bg-white/10 {FOCUS}" aria-expanded="false" aria-controls="site-nav" aria-label="Menu">{bars}{cross}</button>
          <nav id="site-nav" class="site-nav order-4 mt-2.5 flex w-full flex-col divide-y divide-stone-200 border-t border-stone-200 nav:order-none nav:mt-0 nav:w-auto nav:flex-row nav:flex-wrap nav:items-center nav:gap-x-5 nav:gap-y-3 nav:divide-y-0 nav:border-t-0 dark:divide-stone-800 dark:border-stone-800" aria-label="Main">
            <details class="nav-menu relative">
              <summary class="{cls('/commands/')} {item} cursor-pointer list-none justify-between gap-1 nav:justify-start">
                Commands
                <svg class="chevron h-3 w-3 transition" viewBox="0 0 12 12" fill="none" stroke="currentColor" stroke-width="1.5" aria-hidden="true"><path d="M3 4.5 6 7.5 9 4.5"/></svg>
              </summary>
              <div class="pb-2 nav:absolute nav:left-0 nav:z-30 nav:mt-3 nav:w-64 nav:rounded-xl nav:border nav:border-stone-200 nav:bg-white nav:p-2 nav:shadow-xl nav:shadow-stone-900/10 dark:nav:border-stone-800 dark:nav:bg-stone-900">
                <a href="/commands/" class="flex min-h-11 items-center rounded-lg px-3 py-2 text-sm font-medium text-stone-900 hover:bg-stone-100 dark:text-white dark:hover:bg-stone-800"{cur("/commands/")}>All commands</a>
                <div class="my-1 border-t border-stone-200 dark:border-stone-800"></div>
                {items}
              </div>
            </details>
            {link("/integrations/", "Integrations")}
            {link("/white-label/", "White-label")}
            {link("/pricing/", "Pricing")}
            {link("/install/", "Install")}
            {link("/blog/", "Blog")}
            {link("/faq/", "FAQ")}
            {link("/audit-request/", "Request an audit")}
          </nav>
          {theme_menu()}
          <a href="/pricing/" class="order-2 inline-flex min-h-11 items-center rounded-lg bg-ember-500 px-4 text-sm font-medium text-stone-950 transition-colors hover:bg-ember-400 nav:order-none {FOCUS}">Get Pro</a>
        </div>
      </header>"""


def footer():
    fl = "inline-block py-3 text-stone-600 hover:text-stone-900 lg:py-0 dark:text-stone-400 dark:hover:text-white"
    fh = "mb-1 text-sm font-medium text-stone-900 lg:mb-3 dark:text-white"
    cmds = "".join(f'<li><a href="/commands/{x["slug"]}/" class="{fl}">{e(x["name"])}</a></li>' for x in COMMANDS)
    return f"""
      <footer class="border-t border-stone-200 pt-12 pb-20 text-sm xl:pb-12 dark:border-stone-800">
        <div class="grid gap-10 sm:grid-cols-2 lg:grid-cols-5">
          <div class="lg:col-span-1">
            <a href="/" class="flex min-h-11 items-center gap-2 font-medium text-stone-900 dark:text-white">
              {MARK_SVG.format(cls="h-7 w-7 rounded-lg dark:ring-1 dark:ring-white/15")}
              SEO Agent
            </a>
            <p class="mt-3 text-stone-600 dark:text-stone-400">Client-ready SEO audits for Claude Code. Built by Dan Lowry.</p>
            <a href="https://linkedin.com/in/dan-lowry-seo" target="_blank" rel="noopener noreferrer" class="lg:mt-3 {fl}">LinkedIn</a>
          </div>
          <div class="lg:col-span-2">
            <h2 class="{fh}">Commands</h2>
            <ul class="grid grid-cols-2 gap-x-6 lg:gap-y-2">{cmds}</ul>
          </div>
          <div>
            <h2 class="{fh}">Product</h2>
            <ul class="flex flex-col lg:gap-2">
              <li><a href="/pricing/" class="{fl}">Pricing</a></li>
              <li><a href="/download/" class="{fl}">Download Lite</a></li>
              <li><a href="/install/" class="{fl}">Install Pro</a></li>
              <li><a href="/commands/" class="{fl}">All commands</a></li>
              <li><a href="/scoring/" class="{fl}">How scoring works</a></li>
              <li><a href="/integrations/" class="{fl}">Integrations</a></li>
              <li><a href="/white-label/" class="{fl}">White-label reports</a></li>
              <li><a href="/compare/other-claude-seo-agents/" class="{fl}">Compare Claude SEO agents</a></li>
              <li><a href="/compare/your-existing-seo-tools/" class="{fl}">Compare with your SEO tools</a></li>
              <li><a href="/blog/" class="{fl}">Blog</a></li>
              <li><a href="/faq/" class="{fl}">FAQ</a></li>
              <li><a href="/audit-request/" class="{fl}">Request an audit</a></li>
              <li><a href="{LITE_REPO}" target="_blank" rel="noopener noreferrer" class="{fl}">Lite on GitHub</a></li>
            </ul>
          </div>
          <div>
            <h2 class="{fh}">Legal</h2>
            <ul class="flex flex-col lg:gap-2">
              <li><a href="/terms/" class="{fl}">Terms and licence</a></li>
              <li><a href="/refunds/" class="{fl}">Refund policy</a></li>
              <li><a href="/privacy/" class="{fl}">Privacy policy</a></li>
              <li><a href="mailto:{SUPPORT_EMAIL}" class="{fl}">{SUPPORT_EMAIL}</a></li>
            </ul>
          </div>
        </div>
        <p class="mt-10 text-xs text-stone-600 dark:text-stone-400">SEO Agent is an independent product and is not affiliated with or endorsed by Anthropic. Claude and Claude Code are trademarks of Anthropic.</p>
      </footer>"""


def tier_tag(cmd, small=False):
    size = "px-1.5 text-[11px]" if small else "px-2 py-0.5 text-xs"
    if cmd.get("lite"):
        return f'<span class="rounded-md border border-stone-300 font-mono whitespace-nowrap text-stone-700 {size} dark:border-stone-700 dark:text-stone-300">Lite + Pro</span>'
    return f'<span class="rounded-md border border-stone-200 font-mono whitespace-nowrap text-stone-600 {size} dark:border-stone-800 dark:text-stone-400">Pro</span>'


def breadcrumbs(crumbs):
    items = [
        {"@type": "ListItem", "position": i + 1, "name": name, "item": SITE + path}
        for i, (path, name) in enumerate(crumbs)
    ]
    ld = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": items}
    visible = " / ".join(
        f'<a href="{p}" class="inline-block py-3.5 hover:text-stone-900 dark:hover:text-white">{e(n)}</a>' if i < len(crumbs) - 1 else f'<span class="text-stone-700 dark:text-stone-300">{e(n)}</span>'
        for i, (p, n) in enumerate(crumbs)
    )
    return (
        f'<script type="application/ld+json">{json.dumps(ld)}</script>',
        f'<nav class="pt-3 text-xs text-stone-600 dark:text-stone-400" aria-label="Breadcrumb">{visible}</nav>',
    )


OG_IMAGE_PATH = "/assets/og/seo-agent-og.png"
OG_IMAGE_ALT = "SEO Agent logo: SEO and AI search audits in Claude Code"


ORG_LD = {
    "@context": "https://schema.org",
    "@type": "Organization",
    "name": "SEO Agent",
    "url": f"{SITE}/",
    "logo": f"{SITE}/assets/brand/seo-agent-logo-512.png",
}


def og_image_tags():
    # Only reference the cover image once it exists in src/public, so no page shares a broken image.
    img = os.path.join(SRC, "public", OG_IMAGE_PATH.lstrip("/"))
    if not os.path.exists(img):
        return ""
    with open(img, "rb") as f:
        width, height = struct.unpack(">II", f.read(24)[16:24])  # PNG IHDR
    url = SITE + OG_IMAGE_PATH
    return f"""
    <meta property="og:image" content="{url}" />
    <meta property="og:image:width" content="{width}" />
    <meta property="og:image:height" content="{height}" />
    <meta property="og:image:alt" content="{e(OG_IMAGE_ALT)}" />
    <meta name="twitter:image" content="{url}" />"""


def page(path, title, desc, active, crumbs, body, noindex=False, extra_ld=None, canonical=True, og_type="website", head_extra=""):
    """noindex=True writes "noindex"; a string (such as "noindex, follow") is used as the robots value."""
    ld, crumb_html = breadcrumbs(crumbs) if crumbs else ("", "")
    if extra_ld:
        ld += f'<script type="application/ld+json">{json.dumps(extra_ld)}</script>'
    if path == "/":
        ld += f'<script type="application/ld+json">{json.dumps(ORG_LD)}</script>'
    robots_value = noindex if isinstance(noindex, str) else "noindex"
    robots = f'<meta name="robots" content="{robots_value}" />\n    ' if noindex else ""
    doc = f"""<!doctype html>
<html lang="en-GB">
  <head>
    <meta charset="UTF-8" />
    <link rel="icon" href="/favicon.ico" sizes="48x48" />
    <link rel="icon" type="image/svg+xml" href="/favicon.svg" />
    <link rel="apple-touch-icon" href="/apple-touch-icon.png" />
    <link rel="manifest" href="/site.webmanifest" />
    <meta name="theme-color" content="#1C1917" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <meta name="description" content="{e(desc)}" />
    {robots}{f'<link rel="canonical" href="{SITE}{path}" />' if canonical else ""}
    <meta property="og:type" content="{og_type}" />
    <meta property="og:site_name" content="SEO Agent" />
    <meta property="og:locale" content="en_GB" />
    <meta property="og:title" content="{e(title)}" />
    <meta property="og:description" content="{e(desc)}" />
    <meta property="og:url" content="{SITE}{path}" />
    <meta name="twitter:card" content="summary_large_image" />
    <meta name="twitter:title" content="{e(title)}" />
    <meta name="twitter:description" content="{e(desc)}" />{og_image_tags()}
    {head_extra}{sale_head()}<script>document.documentElement.classList.add("js");try{{var t=localStorage.getItem("theme");if(t==="dark"||(t!=="light"&&matchMedia("(prefers-color-scheme: dark)").matches))document.documentElement.classList.add("dark")}}catch(e){{}}</script>
    <link rel="stylesheet" href="/style.css" />
    <script type="speculationrules">{{"prerender":[{{"where":{{"and":[{{"href_matches":"/*"}},{{"not":{{"href_matches":"/thanks/*"}}}}]}},"eagerness":"moderate"}}]}}</script>
    <meta name="google-site-verification" content="P4cbHF4VZsLHwY0dEidj9pTNeCHEstbpvItpHZT1vc0" />
    <script defer src="https://cloud.umami.is/script.js" data-website-id="bea2206c-f922-4e5a-a74a-1ec89a546785"></script>
    <title>{e(title)}</title>
    {ld}
  </head>
  <body class="min-h-screen bg-paper font-sans text-base font-normal text-stone-800 dark:text-stone-200">
    <a href="#main" class="sr-only rounded-lg bg-white px-4 py-2 text-sm font-medium text-stone-900 shadow-lg focus:not-sr-only focus:fixed focus:top-4 focus:left-4 focus:z-[60] {FOCUS}">Skip to main content</a>
    {sale_banner()}<div class="mx-auto flex max-w-5xl flex-col px-6">
      {header(path)}
      <main id="main" tabindex="-1" class="focus:outline-none">
      {crumb_html}
      {body}
      </main>
      {footer()}
    </div>
    {WHATSAPP_BTN}
    <script type="module" src="/main.js"></script>
  </body>
</html>
"""
    out = os.path.join(SRC, path.strip("/"), "index.html") if path != "/" else os.path.join(SRC, "index.html")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w") as f:
        f.write(doc)
    return None if noindex else path


def hero(eyebrow, h1, lead, tag="", h1_html=None):
    chips = (
        f'<div class="flex flex-wrap items-center gap-3"><p class="prompt font-mono text-sm text-stone-600 dark:text-stone-400">{e(eyebrow)}</p>{tag}</div>'
        if eyebrow
        else ""
    )
    return f"""
      <section class="flex flex-col gap-5 py-14 sm:py-20">
        {chips}
        <h1 class="max-w-3xl font-display text-4xl leading-[1.08] font-normal tracking-[-0.015em] text-balance text-stone-950 sm:text-[3.25rem] dark:text-white">{h1_html or e(h1)}</h1>
        <p class="max-w-2xl text-lg {P}">{lead}</p>
      </section>"""


def section(title, inner, sid=None, pad="pb-16"):
    idattr = f' id="{sid}"' if sid else ""
    return f"""
      <section{idattr} class="reveal scroll-mt-10 {pad}">
        <h2 class="{H2}">{e(title)}</h2>
        {inner}
      </section>"""


def code(text):
    return f'<pre class="{PRE}"><code>{e(text)}</code></pre>'


def ul(items):
    lis = "".join(f'<li class="flex gap-3"><span class="mt-2.5 h-1.5 w-1.5 shrink-0 rounded-full bg-stone-400 dark:bg-stone-600"></span><span>{i}</span></li>' for i in items)
    return f'<ul class="flex flex-col gap-3 {P}">{lis}</ul>'


def table(rows, head=None, mono_first=True):
    # Two column tables stack into label/value pairs on phones; wider tables
    # tighten their padding and wrap instead of forcing the page wider.
    stack = len(rows[0]) == 2
    cell = "block px-5 sm:table-cell sm:py-3" if stack else "px-3 py-3 sm:px-5"
    thead = ""
    if head:
        ths = "".join(f'<th class="px-3 py-3 font-semibold text-stone-900 sm:px-5 dark:text-white">{e(h)}</th>' for h in head)
        hide = " hidden sm:table-header-group" if stack else ""
        thead = f'<thead class="border-b border-stone-200 bg-stone-50 dark:border-stone-800 dark:bg-stone-900{hide}"><tr>{ths}</tr></thead>'
    trs = []
    for i, row in enumerate(rows):
        border = "" if i == len(rows) - 1 else ' class="border-b border-stone-200 dark:border-stone-800"'
        tds = []
        for j, val in enumerate(row):
            pad = (" pt-3 pb-0.5" if j == 0 else " pt-0.5 pb-3") if stack else ""
            if j == 0 and mono_first:
                tds.append(f'<td class="{cell}{pad} font-mono break-words text-stone-900 sm:whitespace-nowrap dark:text-white">{val}</td>')
            elif j == 0 and stack:
                tds.append(f'<td class="{cell}{pad} font-medium text-stone-900 sm:font-normal sm:text-stone-600 dark:text-white sm:dark:text-stone-400">{val}</td>')
            else:
                tds.append(f'<td class="{cell}{pad} text-stone-600 dark:text-stone-400">{val}</td>')
        trs.append(f"<tr{border}>{''.join(tds)}</tr>")
    return f'<div class="overflow-x-auto rounded-xl border border-stone-200 dark:border-stone-800"><table class="w-full border-collapse text-left text-sm">{thead}<tbody>{"".join(trs)}</tbody></table></div>'


def steps(items):
    out = []
    for n, (t, d) in enumerate(items, 1):
        out.append(f"""<li class="{CARD} flex gap-4">
          <span class="font-mono text-sm leading-6 text-stone-600 tabular-nums dark:text-stone-400">{n:02d}</span>
          <div><h3 class="font-medium text-stone-900 dark:text-white">{e(t)}</h3><p class="mt-1 text-sm {P}">{d}</p></div>
        </li>""")
    return f'<ol class="grid gap-4 sm:grid-cols-2">{"".join(out)}</ol>'


def faq_list(items):
    """Items are (question, answer) or (question, answer, True) for a sale-only entry."""
    out = []
    for item in items:
        q, a = item[0], item[1]
        sale_attr = " data-sale" if len(item) > 2 and item[2] else ""
        out.append(f"""<details{sale_attr} class="group rounded-xl border border-stone-200 dark:border-stone-800">
          <summary class="flex cursor-pointer list-none items-center justify-between gap-4 p-5 font-medium text-stone-900 dark:text-white">{e(q)}<span class="text-stone-600 transition group-open:rotate-45 dark:text-stone-400">+</span></summary>
          <div class="px-5 pb-5 text-sm leading-relaxed {P}">{a}</div>
        </details>""")
    return f'<div class="flex flex-col gap-3">{"".join(out)}</div>'


def cta(audit_line=True, bare=False):
    """bare=True drops the card, for a CTA that sits in its own band."""
    extra = (
        f'<p class="mt-5 text-sm {P}">Would rather not run it yourself? <a href="/audit-request/" class="{LINK}">Request an audit</a> and Dan will run it for you.</p>'
        if audit_line
        else ""
    )
    return f"""
      <section class="{"pb-24 text-center" if bare else "mb-20 rounded-2xl border border-stone-200 bg-white p-8 text-center dark:border-stone-800 dark:bg-stone-900"}">
        <h2 class="font-display {"text-4xl leading-[1.1] sm:text-5xl" if bare else "text-3xl"} font-normal tracking-[-0.01em] text-balance text-stone-900 dark:text-white">Client-ready audits, kept up to date for you</h2>
        <p class="mx-auto mt-3 max-w-xl {P}">SEO Agent Pro unlocks all eight commands, full audits and branded PDF reports for {sub_price()}, and every improvement reaches you automatically. Cancel any time.</p>
        <div class="mt-6 flex flex-wrap justify-center gap-3">
          <a href="/pricing/" {BTN}>Get SEO Agent Pro</a>
          <a href="/download/" {BTN2}>Try Lite free</a>
        </div>
        {extra}
      </section>"""


def c(t):
    return f'<code class="rounded bg-stone-100 px-1.5 py-0.5 font-mono text-[0.85em] text-stone-900 dark:bg-stone-800 dark:text-stone-100">{e(t)}</code>'


# ---------------------------------------------------------------- commands
COMMANDS = [
    {
        "slug": "audit",
        "lite": "Lite runs Snapshot audits of up to 10 pages. Pro unlocks Full audits of up to 500 pages, every specialist and the PDF report.",
        "cmd": "/seo audit <url>",
        "name": "Full site audit",
        "short": "Full site audit: crawl, parallel specialists, health score, action plan",
        "title": "/seo audit: full website SEO audit in Claude Code | SEO Agent",
        "desc": "Run a full website SEO audit from Claude Code. Crawls up to 500 pages, runs specialist agents in parallel and returns a 0 to 100 health score with a prioritised action plan.",
        "h1": "A full SEO audit, from crawl to action plan",
        "lead": "One command renders your homepage, crawls the site, hands each area to a specialist agent and brings everything back as a scored report with a prioritised list of fixes.",
        "usage": "/seo audit https://example.com\n/seo audit https://example.com --mode snapshot\n/seo audit https://example.com --mode full",
        "when": [
            "You are taking on a new site and need the whole picture before deciding where to start.",
            "You want a repeatable baseline to measure improvements against after a round of fixes.",
            f"You only need one page checked? Use {c('/seo analyse')} instead, it is faster and more focused.",
        ],
        "steps": [
            ("Render", "Captures raw HTML, rendered HTML, extracted text and whether the site is a JavaScript single page app."),
            ("Detect and crawl", "Works out the business type from homepage signals, then follows internal links up to the page cap while respecting robots.txt."),
            ("Delegate", "Hands technical, content, performance, visual and AI search checks to specialist agents running in parallel. Local, Google and backlink specialists join when the site or your credentials call for them."),
            ("Score", "Rolls findings up into seven weighted categories and a single 0 to 100 health score."),
            ("Save", f"Writes the report, action plan, structured data and screenshots into a {c('{domain}-audit/')} folder."),
            ("Report", "Produces an action plan ordered Critical, High, Medium, Low, with an optional PDF for sharing."),
        ],
        "extra": lambda: section(
            "Snapshot or full audit",
            table(
                [
                    ["Best for", "A quick read on a smaller site", "Larger or e-commerce sites"],
                    ["Crawl cap", "50 pages", "500 pages"],
                    ["Findings", "Top 3 to 5 per specialist", "Complete findings list"],
                    ["Report length", "Up to 10 pages", "No cap"],
                    ["Action plan", "Critical and High items", "All four phases"],
                ],
                head=["", "Snapshot", "Full"],
                mono_first=False,
            )
            + f'<p class="mt-3 text-sm {P}">If you do not pass {c("--mode")}, the audit asks which one you want before it starts crawling.</p>',
        )
        + section(
            "How the health score is weighted",
            table(
                [
                    ["Content quality", "23%"],
                    ["Technical SEO", "22%"],
                    ["On-page SEO", "20%"],
                    ["Schema and structured data", "10%"],
                    ["Performance (Core Web Vitals)", "10%"],
                    ["AI search readiness", "10%"],
                    ["Images", "5%"],
                ],
                head=["Category", "Weight"],
                mono_first=False,
            )
            + f'<p class="mt-3 text-sm {P}">The score is a way to prioritise work, not a prediction of how Google will rank the site. <a href="/scoring/" class="{LINK}">See how scoring works</a>.</p>',
        ),
        "outputs": [
            ["FULL-AUDIT-REPORT.md", "Executive summary, health score and findings by category"],
            ["ACTION-PLAN.md", "Fixes grouped by priority and phase"],
            ["audit-data.json", "Structured data used to build the PDF report"],
            ["findings/*.md", "Evidence from each specialist"],
            ["screenshots/", "Desktop and mobile captures, when Chromium is available"],
            ["PDF report", "Optional A4 report with charts and a roadmap"],
        ],
        "notes": [
            "Every finding must name the affected URLs and show the value actually found. Generic advice that would apply to any site is cut.",
            "The audit reads your public site and writes local files only. It never changes the site being audited.",
            "Core Web Vitals from a crawl are lab data. Connect Google APIs for real field data.",
            "Pages blocked by robots.txt, logins or bot protection cannot be assessed.",
        ],
        "related": ["analyse", "content", "google"],
    },
    {
        "slug": "analyse",
        "lite": "Lite runs the standard single-page analysis. Pro adds every focus mode: technical, schema, sitemap, images and hreflang.",
        "cmd": "/seo analyse <url>",
        "name": "Page and technical analysis",
        "short": "Page and technical analysis (technical, schema, sitemap, images, hreflang)",
        "title": "/seo analyse: page and technical SEO analysis | SEO Agent",
        "desc": "Analyse a single URL for on-page and technical SEO in Claude Code, or focus on technical SEO, schema, XML sitemaps, images or hreflang with one flag.",
        "h1": "Page and technical SEO, one URL at a time",
        "lead": "A focused inspection of a single page covering on-page elements, technical health, structured data, images and performance. Add a focus flag to go deep on one area.",
        "usage": "/seo analyse https://example.com/pricing\n/seo analyse https://example.com --focus technical\n/seo analyse https://example.com --focus schema",
        "when": [
            "You have just published or changed a page and want to check it before it is crawled.",
            "An audit flagged a problem area and you want the detail for one page.",
            "You need JSON-LD generated, a sitemap reviewed or hreflang validated.",
        ],
        "extra": lambda: section(
            "Focus modes",
            table(
                [
                    ["--focus technical", "Crawlability, indexability, security, URL structure, mobile, Core Web Vitals, structured data, JavaScript rendering and IndexNow"],
                    ["--focus schema", "Detects and validates Schema.org markup against Google's requirements and generates JSON-LD"],
                    ["--focus sitemap", "Reviews XML sitemaps and generates new ones from industry templates"],
                    ["--focus images", "Alt text, file formats, responsive images, lazy loading and layout shift prevention"],
                    ["--focus hreflang", "Audits, validates and generates hreflang for international sites"],
                ],
                head=["Flag", "What it covers"],
            ),
        ),
        "checks": [
            "Title tag, meta description, headings and internal links",
            "Canonical tags, indexability and robots directives",
            "Security headers, HTTPS and mobile rendering",
            "Existing schema, validation errors and missing opportunities",
            "Image weight, format and alt text",
        ],
        "outputs": [
            ["Single report", "Findings ordered Critical, High, Medium, Low"],
            ["Evidence", "The exact values found on the page for every issue"],
            ["Fixes", "Specific changes, including ready to paste JSON-LD where relevant"],
        ],
        "notes": [
            "One command covers what would otherwise be six separate checks: page, technical, schema, sitemap, images and hreflang.",
            f"For a whole site, run {c('/seo audit')} first and use this command to dig into individual pages.",
        ],
        "related": ["audit", "content", "geo"],
    },
    {
        "slug": "content",
        "cmd": "/seo content <url>",
        "name": "Content quality and briefs",
        "short": "E-E-A-T content analysis, plus content briefs by topic",
        "title": "/seo content: E-E-A-T analysis and content briefs | SEO Agent",
        "desc": "Assess content quality against Google's E-E-A-T guidelines, find thin content and check AI citation readiness, or generate a competitive content brief for any topic.",
        "h1": "Judge the content you have, brief the content you need",
        "lead": "Two modes of one job. Point it at a URL to assess experience, expertise, authority and trust. Give it a topic to get a competitive brief with word counts for each section.",
        "usage": "/seo content https://example.com/blog/guide\n/seo content brief \"best running shoes for flat feet\"\n/seo content brief \"pricing page\" https://example.com/pricing",
        "when": [
            "A page is indexed but not ranking and you suspect the content is the problem.",
            "You are planning new content and want a brief based on what currently ranks.",
            "You want to improve an existing page, pass the URL and a topic for an improvement brief.",
        ],
        "checks": [
            "E-E-A-T signals based on Google's Search Quality Rater Guidelines",
            "Thin and duplicate content",
            "Readability and depth compared with competing pages",
            "AI citation readiness: clear, quotable, self-contained answers",
        ],
        "outputs": [
            ["Content report", "Scores and evidence for each quality signal"],
            ["Content brief", "Outline with per-section word counts, keywords and competitor scoring"],
            ["Page templates", "Structures for common page types"],
        ],
        "notes": [
            "When an analysis finds gaps, it offers an improvement brief for the same URL. That loop is the intended workflow.",
            "Briefs guide writers. They are not a substitute for first-hand expertise on the topic.",
        ],
        "related": ["audit", "geo", "strategy"],
    },
    {
        "slug": "local",
        "cmd": "/seo local <url>",
        "name": "Local SEO and maps",
        "short": "Local SEO: GBP, NAP, citations, reviews, geo-grid",
        "title": "/seo local: local SEO and Google Business Profile audit | SEO Agent",
        "desc": "Audit local SEO from Claude Code: Google Business Profile, NAP consistency, citations, reviews, local schema, location pages and geo-grid rank tracking.",
        "h1": "Local SEO and map pack visibility",
        "lead": "Everything location based in one command, from Google Business Profile completeness and NAP consistency to reviews, citations and geo-grid rankings.",
        "usage": "/seo local https://example.com\n/seo local \"Example Plumbing Manchester\"",
        "when": [
            "The business serves customers in a physical area: shops, trades, clinics, offices.",
            "Map pack rankings have dropped or vary a lot across the service area.",
            "You manage several locations and need to check consistency between them.",
        ],
        "checks": [
            "Google Business Profile completeness",
            "Name, address and phone consistency across the web",
            "Citation health and review signals, including sentiment",
            "LocalBusiness schema and location page quality",
            "Geo-grid rank tracking and competitor radius mapping, where API access allows",
        ],
        "outputs": [
            ["Local SEO report", "Findings with evidence, ordered by severity"],
            ["Map data", "Grids and radius maps included as evidence within the report"],
        ],
        "notes": [
            f"Also runs automatically inside {c('/seo audit')} when a local business is detected.",
            "Deeper review intelligence and geo-grid data depend on the APIs you connect.",
        ],
        "related": ["audit", "google", "backlinks"],
    },
    {
        "slug": "geo",
        "cmd": "/seo geo <url>",
        "name": "AI search readiness",
        "short": "AI Overviews, ChatGPT and Perplexity readiness",
        "title": "/seo geo: AI search and generative engine optimisation | SEO Agent",
        "desc": "Check how ready a site is to be cited by Google AI Overviews, ChatGPT search and Perplexity. Scores citability, structure, AI crawler access and brand signals, page by page across a whole site.",
        "h1": "Get cited in AI answers",
        "lead": "Generative engine optimisation checks for Google AI Overviews, AI Mode, ChatGPT search and Perplexity. It treats AI search as SEO fundamentals applied to new surfaces, which is Google's own position. Site mode scores every key page and tells you which to fix first.",
        "usage": "/seo geo https://example.com\n/seo geo https://example.com/guides/topic\n/seo geo https://example.com --site\n/seo geo https://example.com --site --pages 60\n/seo geo --sf-csv internal_all.csv",
        "when": [
            "Traffic from classic results is flat while AI answers take more space on the results page.",
            "Competitors are being cited in AI answers for your topics and you are not.",
            "You want to know whether AI crawlers can reach your content at all.",
            "You need to know which pages to improve first across a whole site, not just one URL.",
        ],
        "checks": [
            "Citability: self-contained passages, clear definitions and specific facts",
            "Structure: heading hierarchy, question led headings, lists and tables",
            "Multi-modal content: images, video and data visuals",
            "Authority and brand mention signals across the web",
            "AI crawler access in robots.txt and llms.txt status",
            "Site mode: the queries each page is likely to answer, its strongest and weakest passages, and the questions it leaves unanswered",
            "Server HTML only, the version AI crawlers read, since they do not run JavaScript",
        ],
        "outputs": [
            ["GEO report", "Scores for each criterion with passage level evidence"],
            ["Rewrites", "Suggested changes to make key passages easier to cite"],
            ["Page scores", "Site mode: a CSV and Excel file with one row per page, giving an estimated score, likely queries, priority and the top fix"],
        ],
        "notes": [
            "Where community advice contradicts Google's published guidance, the report follows Google and notes the difference.",
            f'Scoring is based on published AI search studies from Princeton, Zyppy and Ahrefs. <a href="/scoring/" class="{LINK}">See how scoring works</a>.',
            "Nobody can guarantee a citation. The aim is to remove the reasons a page would be passed over.",
            "Page scores are estimates from a single AI review plus rule-based checks. Use them to decide what to fix first, not as a measure of current AI visibility.",
            "Site mode scores 25 pages by default, picking the most important from your sitemap, and reviews each page once to keep token use predictable. Screaming Frog is optional: pass its export to score exactly the pages it crawled.",
        ],
        "related": ["content", "analyse", "audit"],
    },
    {
        "slug": "backlinks",
        "cmd": "/seo backlinks <url>",
        "name": "Backlink analysis",
        "short": "Backlink profile via free APIs",
        "title": "/seo backlinks: backlink profile analysis | SEO Agent",
        "desc": "Analyse a backlink profile in Claude Code using free data from Moz, Bing Webmaster Tools and Common Crawl: referring domains, anchor text, toxic links and competitor gaps.",
        "h1": "Backlink analysis without another subscription",
        "lead": "Referring domains, anchor text balance, toxic links and competitor gaps, built on free data sources. Add free Moz and Bing keys for richer data.",
        "usage": "/seo backlinks https://example.com\n/seo backlinks gap https://example.com https://competitor.com\n/seo backlinks toxic https://example.com\n/seo backlinks setup",
        "when": [
            "You want to understand why a competitor outranks you despite similar content.",
            "You suspect spammy or unnatural links and need a disavow shortlist.",
            "You are planning link building and need to know where the gaps are.",
        ],
        "extra": lambda: section(
            "Data sources",
            table(
                [
                    ["Common Crawl", "Always on", "Domain level rank and presence data"],
                    ["Verification crawler", "Always on", "Checks that known backlinks still exist"],
                    ["Moz API", "Free sign up", "Domain Authority, Page Authority, Spam Score, linking domains, anchors"],
                    ["Bing Webmaster Tools", "Free sign up", "Inbound links and anchor text"],
                ],
                head=["Source", "Access", "Provides"],
                mono_first=False,
            ),
        ),
        "outputs": [
            ["Profile overview", "Referring domains, follow ratio, diversity and trend"],
            ["Anchor text", "Distribution against healthy benchmarks"],
            ["Toxic links", "Flagged domains with disavow recommendations"],
            ["Link gap", "Domains linking to competitors but not to you"],
        ],
        "notes": [
            f"Run {c('/seo backlinks setup')} for step by step instructions on adding free API keys.",
            "Free sources see fewer links than paid tools, so treat counts as a floor rather than a total.",
        ],
        "related": ["audit", "strategy", "local"],
    },
    {
        "slug": "strategy",
        "cmd": "/seo strategy [mode]",
        "name": "SEO strategy and planning",
        "short": "Planning: cluster, programmatic, competitor pages, ecommerce",
        "title": "/seo strategy: SEO plans, topic clusters and programmatic SEO | SEO Agent",
        "desc": "Plan what to build next: industry SEO strategies and roadmaps, SERP overlap topic clusters, programmatic SEO, competitor comparison pages and e-commerce SEO.",
        "h1": "Plan what to build next",
        "lead": "Audits look at what exists. Strategy plans what to create: roadmaps, topic clusters, pages at scale, comparison pages and product SEO.",
        "usage": "/seo strategy plan saas\n/seo strategy cluster \"project management software\"\n/seo strategy programmatic\n/seo strategy competitor-pages\n/seo strategy ecommerce https://shop.example.com",
        "when": [
            "You have fixed the technical basics and need a content and growth roadmap.",
            "You want to build topical authority with a hub and spoke structure.",
            "You are considering hundreds of templated pages and want to avoid thin content.",
        ],
        "extra": lambda: section(
            "Modes",
            table(
                [
                    ["plan &lt;type&gt;", "Industry specific strategy, competitive analysis and an implementation roadmap"],
                    ["cluster &lt;seed&gt;", "Groups keywords by shared search results into hub and spoke clusters with internal linking"],
                    ["programmatic", "Templates, URL patterns and safeguards against thin content and index bloat"],
                    ["competitor-pages", "\"X vs Y\" and \"alternatives to X\" pages with feature comparisons"],
                    ["ecommerce &lt;url&gt;", "Product schema, Google Shopping visibility and marketplace keyword gaps"],
                ],
                head=["Mode", "What it produces"],
            ),
        ),
        "outputs": [
            ["Strategy documents", "Plan, site structure, content calendar and roadmap"],
            ["Cluster map", "Visual map of topics and how pages should link"],
        ],
        "notes": [
            "Modes are designed to chain: cluster output feeds a plan, and a plan can hand off to programmatic or competitor pages.",
            f"Audits recommend {c('/seo strategy')} rather than running it, so strategy stays a deliberate step.",
        ],
        "related": ["content", "audit", "backlinks"],
    },
    {
        "slug": "google",
        "cmd": "/seo google [cmd]",
        "name": "Google SEO APIs",
        "short": "GSC, PageSpeed Insights, CrUX, GA4, Indexing APIs",
        "title": "/seo google: Search Console, PageSpeed, CrUX and GA4 in Claude Code | SEO Agent",
        "desc": "Pull real Google data into Claude Code: Search Console performance and URL inspection, PageSpeed Insights, CrUX field data with 25 week history, GA4 organic traffic and the Indexing API.",
        "h1": "Real Google data, straight into your terminal",
        "lead": "Crawls tell you what a page looks like. Google's own APIs tell you how it performs: real Chrome user metrics, index status, search clicks and organic traffic. Google does not charge for these APIs.",
        "usage": "/seo google setup\n/seo google pagespeed https://example.com\n/seo google gsc sc-domain:example.com\n/seo google inspect https://example.com/page\n/seo google ga4",
        "when": [
            "You need field data for Core Web Vitals rather than a lab estimate.",
            "Pages are not appearing in search and you want Google's view of why.",
            "You want clicks, impressions and organic landing pages alongside audit findings.",
        ],
        "extra": lambda: section(
            "Access levels",
            table(
                [
                    ["API key", "PageSpeed, CrUX, CrUX history, YouTube, NLP, Knowledge Graph and Web Risk checks"],
                    ["+ service account", "Search Console performance, URL inspection, sitemaps and the Indexing API"],
                    ["+ GA4 property", "Organic traffic and top organic landing pages"],
                    ["+ Google Ads", "Keyword ideas and search volume from Keyword Planner"],
                ],
                head=["Credentials", "Unlocks"],
                mono_first=False,
            )
            + f'<p class="mt-3 text-sm {P}">Run {c("/seo google setup")} for step by step instructions to create a Google Cloud project and credentials.</p>',
        ),
        "outputs": [
            ["Performance data", "Lab and field Core Web Vitals for mobile and desktop"],
            ["Search data", "Clicks, impressions, CTR and position by query and page"],
            ["Index status", "Canonical, crawl and coverage details per URL"],
            ["Traffic data", "Organic sessions and landing pages from GA4"],
        ],
        "notes": [
            f"When credentials are present, {c('/seo audit')} brings in Google data automatically.",
            "Submitting URLs through the Indexing API does not guarantee they will be indexed.",
        ],
        "related": ["audit", "analyse", "local"],
    },
]
BY_SLUG = {x["slug"]: x for x in COMMANDS}


def command_page(cmd):
    body = hero(cmd["cmd"], cmd["h1"], cmd["lead"], tier_tag(cmd))
    body += section("Usage", code(cmd["usage"]))
    note = cmd.get("lite") or f"This command is part of SEO Agent Pro, from {PRO_MONTHLY} a month. <a href=\"/pricing/\" class=\"{LINK}\">Compare Lite and Pro</a>."
    if cmd.get("lite"):
        note += f' <a href="/pricing/" class="{LINK}">Compare Lite and Pro</a>.'
    body += f'<div class="-mt-8 mb-16 rounded-xl border border-ember-500/20 bg-ember-500/5 px-5 py-4 text-sm {P}">{note}</div>'
    body += section("When to use it", ul(cmd["when"]))
    if "steps" in cmd:
        body += section("What happens when it runs", steps(cmd["steps"]))
    if "checks" in cmd:
        body += section("What it checks", ul(cmd["checks"]))
    if "extra" in cmd:
        body += cmd["extra"]()
    body += section("What you get", table(cmd["outputs"], head=["Output", "Contents"]))
    body += section("Good to know", ul(cmd["notes"]))
    rel = "".join(
        f'<a href="/commands/{r}/" class="{CARD} block transition hover:border-stone-400 dark:hover:border-stone-600"><span class="font-mono text-sm text-stone-900 dark:text-white">{e(BY_SLUG[r]["cmd"])}</span><p class="mt-1 text-sm {P}">{e(BY_SLUG[r]["name"])}</p></a>'
        for r in cmd["related"]
    )
    body += section("Related commands", f'<div class="grid gap-4 sm:grid-cols-3">{rel}</div>')
    body += cta()
    return page(
        f"/commands/{cmd['slug']}/",
        cmd["title"],
        cmd["desc"],
        "/commands/",
        [("/", "Home"), ("/commands/", "Commands"), (f"/commands/{cmd['slug']}/", cmd["name"])],
        body,
    )


def commands_hub():
    cards = "".join(
        f"""<a href="/commands/{x['slug']}/" class="{CARD} group flex flex-col gap-2 transition hover:border-stone-400 dark:hover:border-stone-600">
          <span class="flex items-center justify-between font-mono text-xs text-stone-600 dark:text-stone-400">{i:02d}{tier_tag(x, small=True)}</span>
          <span class="font-mono text-sm font-semibold text-stone-900 dark:text-white">{e(x['cmd'])}</span>
          <span class="text-sm {P}">{e(x['lead'].split('. ')[0].rstrip('.'))}.</span>
          <span class="mt-auto pt-2 text-sm text-ember-700 dark:text-ember-500">Learn more →</span>
        </a>"""
        for i, x in enumerate(COMMANDS, 1)
    )
    body = hero(
        "8 commands · 8 skills · 8 agents",
        "Every SEO Agent command",
        "Eight commands cover the whole job, from a full audit to strategy and Google data. Lite includes Snapshot audits and page analysis; Pro unlocks everything.",
    )
    body += section("All commands", f'<div class="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">{cards}</div>')
    body += section(
        "Where to start",
        ul(
            [
                f"New to a site? Start with {c('/seo audit')} for the full picture and a prioritised action plan.",
                f"Checking one page? Use {c('/seo analyse')}, with a focus flag if you already know the problem area.",
                f"Planning growth? Use {c('/seo strategy')} once the technical basics are in place.",
                f"Have Google access? Run {c('/seo google setup')} so audits can use real field and search data.",
            ]
        ),
    )
    body += section(
        "Why SEO Agent",
        f'<p class="{P}">Other Claude SEO tools tend to grow into long lists of overlapping skills, and their output usually needs reworking before a client sees it. SEO Agent takes a different approach. It is built by an SEO with more than 12 years in the industry, keeps the whole job to eight commands, and produces audits that are ready to present: evidence-backed findings, a health score, a prioritised action plan and an optional PDF report.</p>',
    )
    body += cta()
    return page(
        "/commands/",
        "SEO Agent commands: 8 SEO commands for Claude Code",
        "All eight SEO Agent commands for Claude Code: full site audits, page and technical analysis, content, local SEO, AI search, backlinks, strategy and Google APIs.",
        "/commands/",
        [("/", "Home"), ("/commands/", "Commands")],
        body,
    )


# ---------------------------------------------------------------- install
CHIP = "rounded-full border px-2.5 py-0.5 text-xs font-medium"
CHIP_PLAT = f"{CHIP} border-stone-200 text-stone-600 dark:border-stone-700 dark:text-stone-300"
CHIP_REC = f"{CHIP} border-emerald-500/30 bg-emerald-500/10 text-emerald-800 dark:text-emerald-300"
ICON_APPLE = '<svg class="h-3 w-3" viewBox="0 0 16 16" fill="currentColor" aria-hidden="true"><path d="M11.2 8.5c0-1.5 1.2-2.2 1.3-2.3-.7-1-1.8-1.2-2.2-1.2-.9-.1-1.8.6-2.3.6-.5 0-1.2-.5-2-.5-1 0-2 .6-2.5 1.6-1.1 1.9-.3 4.6.8 6.1.5.7 1.1 1.6 1.9 1.5.8 0 1.1-.5 2-.5s1.2.5 2 .5c.8 0 1.4-.8 1.9-1.5.6-.9.8-1.7.8-1.7s-1.7-.6-1.7-2.6ZM9.7 4c.4-.5.7-1.2.6-1.9-.6 0-1.4.4-1.8.9-.4.4-.7 1.1-.6 1.8.7.1 1.4-.3 1.8-.8Z"/></svg>'
ICON_LINUX = '<svg class="h-3 w-3" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.5" aria-hidden="true"><rect x="2" y="3" width="12" height="10" rx="2"/><path d="m5 7 2 1.5L5 10M8.5 10.5H11"/></svg>'
ICON_WIN = '<svg class="h-3 w-3" viewBox="0 0 16 16" fill="currentColor" aria-hidden="true"><path d="M1 3.2 6.7 2.4v5.3H1V3.2Zm6.4-.9L15 1.2v6.5H7.4V2.3ZM1 8.3h5.7v5.3L1 12.8V8.3Zm6.4 0H15v6.5l-7.6-1.1V8.3Z"/></svg>'
ICON_CLAUDE = '<svg class="h-3 w-3" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.5" aria-hidden="true"><path d="m4 5 3 3-3 3M8.5 11H12"/></svg>'


def chip(label, icon=""):
    return f'<span class="{CHIP_PLAT} inline-flex items-center gap-1.5">{icon}{label}</span>'


def homebrew_box():
    brew_install = code('/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"')
    brew_reqs = code("brew install git python\nbrew install --cask claude-code")
    return f"""<div class="rounded-2xl border border-stone-200 bg-stone-50 p-6 dark:border-stone-800 dark:bg-stone-900">
      <div class="flex flex-wrap items-center gap-2">{chip("macOS", ICON_APPLE)}<span class="{CHIP} border-ember-500/30 bg-ember-500/10 text-ember-800 dark:text-ember-300">Optional</span></div>
      <h2 class="mt-3 text-xl font-semibold tracking-tight text-stone-900 dark:text-white">Recommended for Mac users: Homebrew</h2>
      <p class="mt-4 {P}">If you are on a Mac and do not already have Python, Git or Claude Code, <a href="https://brew.sh/" target="_blank" rel="noopener noreferrer" class="{LINK}">Homebrew</a> is the simplest way to get them. It is a free package manager that installs and updates tools with one short command each, which is especially handy if you do not use the terminal often.</p>
      <p class="mt-5 mb-2 text-sm font-medium text-stone-900 dark:text-white">1. Install Homebrew</p>
      {brew_install}
      <p class="mt-2 text-sm {P}">The installer explains what it will do before it starts. When it finishes, run the commands it shows under "Next steps" so the {c("brew")} command works in new terminal windows.</p>
      <p class="mt-5 mb-2 text-sm font-medium text-stone-900 dark:text-white">2. Install the requirements</p>
      {brew_reqs}
      <p class="mt-2 text-sm {P}">Then open Claude Code with {c("claude")}, sign in, and follow Option 1 or Option 2 below.</p>
      <p class="mt-5 border-t border-stone-200 pt-4 text-xs text-stone-600 dark:border-stone-800 dark:text-stone-400">Homebrew is a personal recommendation only. SEO Agent has no affiliation with Homebrew, and Homebrew is not needed to use SEO Agent. Current system requirements are listed on <a href="https://brew.sh/" target="_blank" rel="noopener noreferrer" class="underline underline-offset-2">brew.sh</a>.</p>
    </div>"""


OPTION_STYLE = os.environ.get("OPTION_STYLE", "terminal")


def option_head_chips(o):
    rec = f'<span class="{CHIP_REC}">Recommended</span>' if o["rec"] else ""
    return rec + "".join(chip(l, i) for l, i in o["plats"])


def render_option(o):
    body = o["body"]()
    chips = option_head_chips(o)
    if OPTION_STYLE == "terminal":
        return f"""<section id="{o['id']}" class="scroll-mt-10 pb-12">
        <div class="overflow-hidden rounded-2xl border border-stone-200 dark:border-stone-800">
          <div class="flex flex-wrap items-center gap-3 border-b border-stone-200 bg-stone-100 px-5 py-3 dark:border-stone-800 dark:bg-stone-900">
            <span class="flex gap-1.5" aria-hidden="true"><span class="h-3 w-3 rounded-full bg-rose-400/80"></span><span class="h-3 w-3 rounded-full bg-amber-400/80"></span><span class="h-3 w-3 rounded-full bg-emerald-400/80"></span></span>
            <h2 class="font-mono text-sm text-stone-900 dark:text-white"><span class="text-stone-600 dark:text-stone-400">~/option-{o['n']}</span> {e(o['title'])}</h2>
            <div class="flex flex-wrap gap-2 sm:ml-auto">{chips}</div>
          </div>
          <div class="p-5 sm:p-6">{body}</div>
        </div>
      </section>"""
    if OPTION_STYLE == "rail":
        return f"""<section id="{o['id']}" class="scroll-mt-10 pb-14">
        <div class="border-l-2 border-ember-500/70 pl-5 sm:pl-7">
          <p class="font-mono text-xs font-medium tracking-wide text-ember-700 dark:text-ember-500">Option {o['n']}</p>
          <h2 class="mt-1 text-2xl font-semibold tracking-tight text-stone-900 dark:text-white">{e(o['title'])}</h2>
          <div class="mt-3 mb-5 flex flex-wrap gap-2">{chips}</div>
          {body}
        </div>
      </section>"""
    # default: numbered cards
    return f"""<section id="{o['id']}" class="scroll-mt-10 pb-8">
        <div class="rounded-2xl border border-stone-200 p-5 sm:p-7 dark:border-stone-800 dark:bg-stone-900/40">
          <div class="mb-5 flex flex-wrap items-start gap-4">
            <span class="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-ember-500 font-mono text-sm font-medium text-stone-950">0{o['n']}</span>
            <div class="min-w-0 flex-1">
              <h2 class="text-xl font-semibold tracking-tight text-stone-900 dark:text-white">{e(o['title'])}</h2>
              <div class="mt-2 flex flex-wrap gap-2">{chips}</div>
            </div>
          </div>
          {body}
        </div>
      </section>"""


def install_options_for(product):
    """Install options for 'pro' (zip download) or 'lite' (public GitHub)."""
    if product == "pro":
        return [
            {
                "id": "plugin", "n": 1, "title": "Plugin install", "rec": True,
                "plats": [("Inside Claude Code", ICON_CLAUDE), ("macOS", ICON_APPLE), ("Linux", ICON_LINUX), ("Windows", ICON_WIN)],
                "body": lambda: f'<p class="mb-4 {P}">Type these into Claude Code itself, not your normal terminal:</p>'
                + code(f"/plugin marketplace add {PRO_SLUG}\n/plugin install {PRO_PLUGIN_ID}")
                + f'<p class="mt-3 text-sm {P}">Restart Claude Code, then run {c("/seo setup")}. It creates the Python environment and browser, and asks for the licence key from your subscription email. Finally, open {c("/plugin")}, choose Marketplaces, select {c("claudeseo")} and turn on auto-update, so the occasional plugin update arrives by itself.</p>',
            },
        ]
    slug = LITE_SLUG
    name = slug.split("/")[1]
    plugin_id = f"{name}@{slug.lower().replace('/', '-')}"
    return [
        {
            "id": "plugin", "n": 1, "title": "Plugin install", "rec": True,
            "plats": [("Inside Claude Code", ICON_CLAUDE), ("macOS", ICON_APPLE), ("Linux", ICON_LINUX), ("Windows", ICON_WIN)],
            "body": lambda: f'<p class="mb-4 {P}">The quickest route, for Claude Code 1.0.33 and later. Type these into Claude Code itself, not your normal terminal:</p>'
            + code(f"/plugin marketplace add {slug}\n/plugin install {plugin_id}\n/seo setup")
            + f'<p class="mt-3 text-sm {P}">Installing the plugin does not run any package managers. {c("/seo setup")} is a one time step that creates the Python environment and browser in Claude\'s plugin data folder.</p>',
        },
        {
            "id": "unix", "n": 2, "title": "Manual install on macOS and Linux", "rec": False,
            "plats": [("macOS", ICON_APPLE), ("Linux", ICON_LINUX)],
            "body": lambda: f'<p class="mb-4 {P}">Run these in your normal terminal (Terminal on a Mac):</p>'
            + code(f"git clone --depth 1 https://github.com/{slug}.git\nbash {name}/install.sh")
            + f'<p class="mt-3 text-sm {P}">The first line downloads a copy of {BRAND} Lite into a folder called {c(name)}. The second runs the installer script inside that folder using {c("bash")}, which is built into macOS and Linux. Neither line needs Homebrew.</p>',
        },
        {
            "id": "windows", "n": 3, "title": "Manual install on Windows", "rec": False,
            "plats": [("Windows PowerShell", ICON_WIN)],
            "body": lambda: f'<p class="mb-4 {P}">Run these in PowerShell:</p>'
            + code(f"git clone --depth 1 https://github.com/{slug}.git\npowershell -ExecutionPolicy Bypass -File {name}\\install.ps1")
            + f'<p class="mt-3 text-sm {P}">The Windows installer uses a local copy rather than piping a remote script, because Claude Code\'s own safety checks flag that pattern. Have a look through {c("install.ps1")} before running it.</p>',
        },
    ]


def install_options(product):
    opts = install_options_for(product)
    if len(opts) == 1:
        return "".join(render_option(o) for o in opts)
    jump = "".join(
        f'<a href="#{o["id"]}" class="{CARD} block transition hover:border-stone-400 dark:hover:border-stone-600"><span class="font-mono text-xs text-ember-700 dark:text-ember-500">Option {o["n"]}</span><span class="mt-1 block font-semibold text-stone-900 dark:text-white">{e(o["title"])}</span><span class="mt-1 block text-xs {P}">{"Recommended for most people" if o["rec"] else ", ".join(l for l, _ in o["plats"])}</span></a>'
        for o in opts
    )
    intro = section("Choose how to install", f'<div class="grid gap-4 sm:grid-cols-3">{jump}</div>', sid="options")
    return intro + "".join(render_option(o) for o in opts)


def requirements(extra_row=None, git=True):
    rows = [
        ["Claude Code", "Anthropic's command line tool, installed and signed in", "claude --version"],
        ["Python 3.10+", "Runs the analysis scripts in an isolated environment", "python3 --version"],
    ]
    if git:
        rows.append(["Git", "Used to download and update the files", "git --version"])
    if extra_row:
        rows.append(extra_row)
    return section(
        "Requirements",
        table(rows, head=["What", "Why it is needed", "Check"], mono_first=False)
        + f'<p class="mt-3 text-sm {P}">Chromium is optional. The installer tries to add it for screenshots and JavaScript rendering, and everything else still works if that step fails.</p>',
    )


def link_cards(items):
    return '<div class="grid gap-4 sm:grid-cols-3">' + "".join(
        f'<a href="{href}" class="{CARD} block hover:border-stone-400 dark:hover:border-stone-600"><span class="font-semibold text-stone-900 dark:text-white">{e(t)}</span><p class="mt-1 text-sm {P}">{d}</p></a>'
        for href, t, d in items
    ) + "</div>"


def install_page():
    body = hero(
        "macOS · Linux · Windows",
        "Install SEO Agent Pro",
        f'Subscribed to Pro? These steps take a few minutes. Looking for the free version? <a href="/download/" class="{LINK}">Download Lite</a>.',
        f'<span class="{CHIP} border-ember-500/30 bg-ember-500/10 text-ember-800 dark:text-ember-300">Pro</span>',
    )
    body += section(
        "Before you start",
        f'<div class="rounded-2xl border border-ember-500/20 bg-ember-500/5 p-6"><p class="{P}">Your subscription email from Polar, our reseller, contains your receipt and your <strong class="text-stone-900 dark:text-white">licence key</strong>. Keep the key handy. There is nothing to download: Claude Code installs Pro for you.</p><p class="mt-3 text-sm {P}">Cannot find the email? Check your spam folder, or contact <a href="mailto:{SUPPORT_EMAIL}" class="{LINK}">{SUPPORT_EMAIL}</a>.</p></div>',
    )
    body += requirements(["Licence key", "Unlocks Pro on up to 3 of your computers", "In your subscription email"])
    body += f'<section id="homebrew" class="scroll-mt-10 pb-16">{homebrew_box()}</section>'
    body += install_options("pro")
    body += section(
        "Check it worked",
        steps(
            [
                ("Start Claude Code", f"Open a terminal and run {c('claude')}."),
                ("Run /seo", f"Type {c('/seo')}. You should see the list of commands or a prompt for a URL."),
                ("Run the health check", f"Use {c('/seo doctor')}. It confirms the Python environment, the browser and your licence."),
                ("Run your first audit", f"Try {c('/seo audit https://your-site.com')} and choose a Snapshot or Full audit."),
            ]
        ),
    )
    body += section(
        "How updates work",
        f'<p class="{P}">While your subscription is active, most improvements reach you the next time you run a command, with nothing to install. Pro fetches its latest instructions from our server, so it needs an internet connection, and it keeps working offline for up to 7 days. The occasional plugin update arrives through Claude Code once auto-update is on.</p>',
    )
    body += section(
        "Common fixes",
        faq_list(
            [
                ("My licence key is not accepted", f"Copy the key again from your subscription email, with no spaces at either end. Each key works on up to 3 computers; if you have replaced a computer, email {SUPPORT_EMAIL} and the old activation can be cleared."),
                ("Pro says my subscription is not active", f"Check your subscription in the Polar customer portal, which your receipt email links to. If it has ended, renew it on the <a href=\"/pricing/\" class=\"{LINK}\">pricing page</a> and Pro works again within the hour. Email {SUPPORT_EMAIL} if it still does not."),
                ("/seo is not recognised", f"Check that {c('/plugin list')} shows seo-agent-pro, then restart Claude Code. If it is missing, run the two install commands again."),
                ("ModuleNotFoundError or other Python errors", f"Run {c('/seo setup')} again. Avoid installing individual packages by hand; SEO Agent uses its own isolated environment."),
                ("Python not found on Windows", "Install Python from python.org with \"Add to PATH\" ticked, then run /seo setup again. SEO Agent tries py -3, python3 and python in turn."),
                ("Audits are slow", f"Full audits crawl up to 500 pages with a polite delay between requests, so large sites take a while. Use a Snapshot audit or {c('/seo analyse')} for quicker checks."),
            ]
        ),
    )
    body += section(
        "Cancel or uninstall",
        f'<p class="mb-4 {P}">To stop paying, cancel your subscription in the Polar customer portal, linked from your receipt email. Pro keeps working until the end of the period you have paid for. To remove Pro from Claude Code:</p>'
        + code(f"/plugin uninstall {PRO_PLUGIN_ID}\n/plugin marketplace remove claudeseo"),
    )
    body += section(
        "Next steps",
        link_cards([
            ("/commands/", "Browse the commands", "What each of the eight commands does."),
            ("/commands/audit/", "Run a full audit", "How the audit works and what it produces."),
            ("/commands/google/", "Connect Google data", "Add Search Console, PageSpeed and GA4."),
        ]),
    )
    return page(
        "/install/",
        "Install SEO Agent Pro: setup guide for Claude Code",
        "How to install SEO Agent Pro on macOS, Linux or Windows: requirements, the plugin install, activating your licence key and fixes for common problems.",
        "/install/",
        [("/", "Home"), ("/install/", "Install")],
        body,
    )


# ---------------------------------------------------------------- pricing
LITE_FEATURES = [
    "Snapshot audits of up to 10 pages",
    f"Single-page analysis with {c('/seo analyse')}",
    "Health score and top findings",
    "Markdown summary report",
]
PRO_FEATURES = [
    "All 8 commands and every mode",
    "Full audits of up to 500 pages",
    "Every specialist agent, run in parallel",
    "Client-ready A4 PDF reports in your own branding",
    "White-label reports: your logo, colours and tone of voice on every export",
    "Google, backlink, local, AI search and strategy tools",
    "GEO scoring based on published AI search studies",
    "Every update, delivered automatically",
    "Use it for client work",
    "Direct access to Dan, the creator",
    "Up to 3 of your computers",
]


SOFTWARE_LD = {
    "@context": "https://schema.org",
    "@type": "SoftwareApplication",
    "name": "SEO Agent",
    "applicationCategory": "DeveloperApplication",
    "operatingSystem": "macOS, Linux, Windows",
    "url": f"{SITE}/",
    "description": "SEO audit commands for Claude Code, with a health score, prioritised action plan and white-label PDF reports.",
    "offers": [
        {"@type": "Offer", "name": "SEO Agent Lite", "price": "0", "priceCurrency": "GBP"},
        {"@type": "Offer", "name": "SEO Agent Pro, monthly", "price": "9.99", "priceCurrency": "GBP",
         "priceSpecification": {"@type": "UnitPriceSpecification", "price": "9.99", "priceCurrency": "GBP", "billingDuration": "P1M"}},
        {"@type": "Offer", "name": "SEO Agent Pro, yearly", "price": "99", "priceCurrency": "GBP",
         "priceSpecification": {"@type": "UnitPriceSpecification", "price": "99", "priceCurrency": "GBP", "billingDuration": "P1Y"}},
    ],
}
if SALE["enabled"]:
    SOFTWARE_LD["offers"][1]["price"] = SALE["sale_amount"]
    if SALE["valid_until"]:
        SOFTWARE_LD["offers"][1]["priceValidUntil"] = SALE["valid_until"]

PROOF_FIGURES = [
    ("100+", "Downloads"),
    ("8", "Commands"),
    ("500", "Pages per Pro audit"),
    (PRO_MONTHLY, "A month, cancel any time"),
]


def proof_strip(centered=True, note=True):
    align = "mx-auto text-center" if centered else ""
    figures = "".join(
        f'<div class="px-4 first:pl-0"><p class="font-display text-4xl font-normal text-stone-900 tabular-nums dark:text-white">{monthly() if n == PRO_MONTHLY else e(n)}</p><p class="mt-1 text-sm text-stone-600 dark:text-stone-400">{e(label)}</p></div>'
        for n, label in PROOF_FIGURES
    )
    line = f'<p class="text-sm {P}">Free to try. Pro is {sub_both()}, {sale_vat()}. Cancel any time.</p>' if note else ""
    return f"""<div class="{align} flex w-full max-w-3xl flex-col gap-4">
          {line}
          <div class="grid grid-cols-2 gap-y-6 divide-stone-200 sm:grid-cols-4 sm:divide-x dark:divide-stone-800">{figures}</div>
        </div>"""


def tick_list(items, accent=False):
    colour = "text-stone-900 dark:text-white" if accent else "text-stone-400 dark:text-stone-500"
    lis = "".join(
        f'<li class="flex gap-3"><svg class="mt-0.5 h-4 w-4 shrink-0 {colour}" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.5" aria-hidden="true"><path d="m3.5 8.5 3 3 6-7"/></svg><span>{i}</span></li>'
        for i in items
    )
    return f'<ul class="flex flex-col gap-2.5 text-sm {P}">{lis}</ul>'


def pricing_cards(buy_href="/pricing/#buy", show_price=False, receipt=False, sale_cta=False):
    """receipt=True swaps the Pro card for the till receipt (homepage). sale_cta=True gives the Pro button
    the sale label, as on the ad landing pages."""
    pro_price = (
        f'<span class="text-4xl font-medium tracking-[-0.02em] text-stone-900 tabular-nums dark:text-white">{monthly()}</span><span class="text-sm {P}">a month, VAT included</span>'
        if show_price
        else f'<span class="text-4xl font-medium tracking-[-0.02em] text-stone-900 tabular-nums dark:text-white">{monthly()}</span><span class="text-sm {P}">a month, cancel any time</span>'
    )
    big = "text-4xl font-medium tracking-[-0.02em] text-stone-900 tabular-nums dark:text-white"
    pro_price_html = (
        f'<p class="mt-5 flex items-baseline gap-2">{pro_price}</p>'
        f'<p class="mt-2 text-sm {P}">Or {yearly()} a year, about two months free.</p>'
    )
    pro_label = "Subscribe monthly" if show_price else get_pro_label("See Pro pricing") if sale_cta else "See Pro pricing"
    pro_buttons = f'<a href="{buy_href}" {BTN.replace("px-5", "px-5 text-center mt-6")}>{pro_label}</a>'
    if show_price:
        pro_buttons += f'<a href="{CHECKOUT_YEARLY_URL}" {BTN2.replace("px-5", "px-5 text-center mt-3")}>Subscribe yearly, {yearly()}</a>'
    pro = receipt_card(buy_href) if receipt else f"""<div class="flex flex-col rounded-2xl border border-ember-500/60 bg-white p-7 shadow-[0_8px_24px_rgba(0,0,0,0.06)] dark:bg-stone-900 dark:shadow-none">
        <div class="flex flex-wrap items-baseline justify-between gap-x-3 gap-y-1"><h3 class="text-lg font-medium text-stone-900 dark:text-white">SEO Agent Pro</h3><span class="font-mono text-xs text-ember-700 dark:text-ember-500">Best for client work</span></div>
        <p class="mt-1 text-sm {P}">Client-ready audits for any size of site.</p>
        {pro_price_html}
        {pro_buttons}
        <div class="mt-6 flex-1">{tick_list(PRO_FEATURES, accent=True)}</div>
      </div>"""
    return f"""<div class="grid gap-6 md:grid-cols-2 {"md:items-start md:gap-10" if receipt else ""}">
      <div class="flex flex-col rounded-2xl border border-stone-200 p-7 dark:border-stone-800">
        <h3 class="text-lg font-medium text-stone-900 dark:text-white">SEO Agent Lite</h3>
        <p class="mt-1 text-sm {P}">Try the approach on a small site.</p>
        <p class="mt-5 text-4xl font-medium tracking-[-0.02em] text-stone-900 md:min-h-[4.25rem] dark:text-white">Free</p>
        <a href="/download/" {BTN2.replace('px-5', 'px-5 text-center mt-6')}>Download Lite</a>
        <div class="mt-6 flex-1">{tick_list(LITE_FEATURES)}</div>
      </div>
      {pro}
    </div>"""


FAQ_WHY_PRO = (
    "Why pay for Pro when free Claude Code SEO agents exist?",
    "Free agents are a good option if you want the widest range of commands and are happy to tidy the output yourself. Pro is built for handing audits to other people. Every finding names the URLs and values found, the report is a PDF in your own branding, and the licence covers client work. If you are not sure, run Lite on the same site as your current tool and compare the results.",
)
FAQ_OWN_BRANDING = (
    "Can I put my own branding on the reports?",
    f'Yes. Set your logo, colours and tone of voice once and every report you export follows them, with no SEO Agent credit line. Several brands are supported, one folder each. See <a href="/white-label/" class="{LINK}">white-label reports</a>.',
)


def pricing_page():
    body = hero(
        "Monthly or yearly · Cancel any time",
        f"Simple pricing: free Lite, or Pro for {PRO_MONTHLY} a month",
        "Pro includes every command, full audits and client-ready PDF reports, and every improvement reaches you automatically. Cancel any time.",
        h1_html=f"Simple pricing: free Lite, or Pro for {sub_price()}",
    )
    body += f'<section id="buy" class="scroll-mt-10 pb-16"><p class="mb-8 {P}">Downloaded 100+ times. Pro is {sub_both()}, {sale_vat()}.</p>{pricing_cards(CHECKOUT_URL, show_price=True)}</section>'
    body += section(
        "Compare Lite and Pro",
        table(
            [
                ["Commands", f"{c('/seo audit')} (Snapshot) and {c('/seo analyse')}", "All 8 commands, every mode and flag"],
                ["Audit size", "Up to 10 pages", "Up to 500 pages"],
                ["Findings", "Top findings", "Complete findings with evidence"],
                ["Reports", "Markdown summary", "Full report, action plan and A4 PDF"],
                ["White-label", "Not included", "Your logo, colours and tone of voice on every PDF"],
                ["Specialists", "Core checks", "Technical, content, performance, visual, AI search, local, Google and backlinks"],
                ["Updates", "Occasional", "Every update, delivered automatically"],
                ["Support", "Bug reports by email", "Direct access to the author"],
                ["Client work", "Allowed under the MIT licence, limited to Snapshot audits", "Yes, with full audits and PDF reports"],
                ["Computers", "Any", "Up to 3"],
                ["Price", "Free", sub_both()],
            ],
            head=["", "Lite", "Pro"],
            mono_first=False,
        ),
    )
    body += section(
        "How buying works",
        steps(
            [
                ("Subscribe", "Choose monthly or yearly and pay securely on Polar's checkout page. Card details never touch this website."),
                ("Check your email", "Polar sends your receipt and your licence key."),
                ("Install", f'Follow the <a href="/install/" class="{LINK}">Pro install guide</a>: two commands in Claude Code, with nothing to download.'),
                ("Activate", f"Paste your licence key when {c('/seo setup')} asks for it. That is it."),
            ]
        ),
    )
    body += section(
        "Pricing questions",
        faq_list(
            [
                *SALE_FAQ,
                ("Is this a subscription?", f"Yes. Pro is {sub_both()}. It renews automatically until you cancel, and you can cancel any time in the Polar customer portal, linked from your receipt email. Pro keeps working until the end of the period you have paid for."),
                ("What happens when SEO Agent improves?", "Most improvements reach you the next time you run a command, with nothing to install. The occasional plugin update arrives through Claude Code once auto-update is on."),
                ("I bought Pro as a one-off. What happens now?", f"Thank you for being an early customer. Email {SUPPORT_EMAIL} and Dan will move you onto the subscription at no cost."),
                ("Do you charge VAT?", f"The prices include any VAT. Our reseller, Polar, is the merchant of record: it handles payment, sales tax and your receipt. Prices may be shown in your local currency at checkout."),
                ("Can I use it for client work?", "Yes. Pro is licensed to you for your own work, including audits and reports you deliver to clients. The reports you produce are yours."),
                ("How many computers can I use?", "Up to 3 computers that you use yourself. If you replace one, get in touch and the old activation can be cleared."),
                ("Can I get a refund?", f'Refunds are at our discretion. Pro starts working as soon as you subscribe, so please try SEO Agent Lite for free first, and you can cancel any time to stop future payments. If Pro does not work as described and we cannot fix it, email {SUPPORT_EMAIL}. See the <a href="/refunds/" class="{LINK}">refund policy</a>.'),
                ("Do I need anything else?", "Claude Code with your own Anthropic account, which you pay for separately. Optional data sources, such as Google APIs or Moz, have their own terms."),
                FAQ_WHY_PRO,
                FAQ_OWN_BRANDING,
            ]
        ),
    )
    ld = SOFTWARE_LD
    return page(
        "/pricing/",
        f"Pricing: SEO Agent Pro from {PRO_MONTHLY} a month | SEO Agent",
        f"SEO Agent pricing: free Lite with Snapshot audits, or Pro for {PRO_MONTHLY} a month or {PRO_YEARLY} a year with all 8 commands, full audits, client-ready PDF reports and every update.",
        "/pricing/",
        [("/", "Home"), ("/pricing/", "Pricing")],
        body,
        extra_ld=ld,
    )


def download_page():
    body = hero(
        "Free · MIT licensed",
        "Download SEO Agent Lite",
        "Lite runs Snapshot audits and single-page analysis in Claude Code, free. It is the quickest way to see how SEO Agent works before upgrading.",
        f'<span class="{CHIP} border-emerald-500/30 bg-emerald-500/10 text-emerald-800 dark:text-emerald-300">Lite</span>',
    )
    body += section(
        "What Lite includes",
        '<div class="grid gap-6 md:grid-cols-2">'
        + f'<div class="{CARD}"><h3 class="mb-4 font-semibold text-stone-900 dark:text-white">Included</h3>{tick_list(LITE_FEATURES)}</div>'
        + f'<div class="{CARD}"><h3 class="mb-4 font-semibold text-stone-900 dark:text-white">Pro only</h3>{tick_list(["Full audits of up to 500 pages", "Client-ready PDF reports", "Content, local, AI search, backlinks, strategy and Google commands", "Focus modes for technical, schema, sitemap, images and hreflang", "Screaming Frog, Ahrefs, Semrush and Sitebulb integrations"], accent=True)}<a href="/pricing/" class="mt-5 inline-block text-sm {LINK}">See Pro pricing</a></div>'
        + "</div>",
    )
    body += requirements()
    body += f'<section id="homebrew" class="scroll-mt-10 pb-16">{homebrew_box()}</section>'
    body += install_options("lite")
    body += section(
        "Check it worked",
        steps(
            [
                ("Start Claude Code", f"Open a terminal and run {c('claude')}."),
                ("Run your first Snapshot audit", f"Try {c('/seo audit https://your-site.com')}. Lite reviews up to 10 pages and reports the top findings."),
            ]
        ),
    )
    body += cta()
    return page(
        "/download/",
        "Download SEO Agent Lite: free SEO audits for Claude Code",
        "Download SEO Agent Lite, the free version of SEO Agent for Claude Code. Snapshot audits of up to 10 pages and single-page SEO analysis, with install steps for macOS, Linux and Windows.",
        "/download/",
        [("/", "Home"), ("/download/", "Download Lite")],
        body,
    )


def thanks_page():
    body = hero(
        "Subscription started",
        "Thank you for subscribing to SEO Agent Pro",
        "Your receipt and licence key are on their way from Polar, our reseller. Here is what to do next.",
    )
    body += section(
        "Next steps",
        steps(
            [
                ("Check your email", f"Look for the email from Polar. It holds your receipt and your licence key. Check spam if it has not arrived within a few minutes."),
                ("Install Pro", f'Follow the <a href="/install/" class="{LINK}">Pro install guide</a>: two commands in Claude Code.'),
                ("Activate your licence", f"Paste your key when {c('/seo setup')} asks for it, then run your first audit."),
                ("Turn on updates", f"Open {c('/plugin')}, choose Marketplaces, select {c('claudeseo')} and turn on auto-update."),
            ]
        ),
    )
    body += section(
        "Need a hand?",
        f'<p class="{P}">Email <a href="mailto:{SUPPORT_EMAIL}" class="{LINK}">{SUPPORT_EMAIL}</a> with your order email address and a short description, and Dan will get back to you.</p>',
    )
    return page("/thanks/", "Thank you | SEO Agent", "Your SEO Agent Pro subscription has started. Next steps to install and activate Pro.", "/thanks/", [], body, noindex=True)


# ---------------------------------------------------------------- legal
def prose(sections_):
    out = []
    for h, paras in sections_:
        out.append(f'<h2 class="mt-10 mb-3 text-xl font-semibold tracking-tight text-stone-900 dark:text-white">{e(h)}</h2>')
        for para in paras:
            if isinstance(para, list):
                out.append(f'<div class="mb-4">{ul(para)}</div>')
            else:
                out.append(f'<p class="mb-4 leading-relaxed {P}">{para}</p>')
    return f'<div class="max-w-3xl pb-20">{"".join(out)}</div>'


def legal_page(path, title, h1, desc, sections_):
    body = hero(f"Last updated {UPDATED}", h1, desc)
    body += prose(sections_)
    return page(path, f"{title} | SEO Agent", desc, path, [("/", "Home"), (path, title)], body)


SELLER = "Daniel Lowry, a sole trader based in the United Kingdom, trading as SEO Agent"


def terms_page():
    return legal_page(
        "/terms/", "Terms and licence", "Terms of sale and licence",
        "The terms that apply when you subscribe to SEO Agent Pro, and the licence for using it.",
        [
            ("Who we are", [f"SEO Agent is made by {SELLER} (\"we\", \"us\"). Contact: <a href=\"mailto:{SUPPORT_EMAIL}\" class=\"{LINK}\">{SUPPORT_EMAIL}</a>."]),
            ("How you buy", [
                "Orders are processed by Polar, our online reseller and merchant of record. Polar takes payment, charges any sales tax or VAT and issues your receipt. Polar's own terms also apply to the purchase.",
                "The price is shown on the pricing page and at checkout, and includes any VAT. SEO Agent Pro is a subscription, billed monthly or yearly in advance in pounds sterling or the local equivalent. It renews automatically at the end of each period until you cancel.",
            ]),
            ("Cancelling your subscription", [
                "You can cancel at any time in the Polar customer portal, which your receipt email links to. Cancelling stops future payments. Pro keeps working until the end of the period you have already paid for, and then your licence key stops working.",
                "If we change the price, we will email you before your next renewal, and you can cancel before the new price applies.",
            ]),
            ("Your licence", [
                "While your subscription is active, we grant you a personal, non-exclusive, non-transferable licence to install and use it, on up to 3 computers that you use yourself.",
                [
                    "You may use it for your own work and for work you do for clients, including audits and reports you deliver to them.",
                    "The reports and other output you create belong to you.",
                    "You may not share, resell, sublicense or publish the Pro files or your licence key, or make them available to others.",
                    "You may not remove or bypass the licence check, or use SEO Agent Pro to build a competing product.",
                ],
                "If you break these licence terms, we may revoke your licence key.",
            ]),
            ("Updates and support", [
                "Your subscription includes every update to SEO Agent Pro while it is active. Most updates are delivered from our server automatically, so Pro needs an internet connection to fetch them; it keeps working offline for up to 7 days.",
                f"Support is by email at {SUPPORT_EMAIL}. We aim to reply within two working days.",
            ]),
            ("Third-party components and services", [
                "SEO Agent includes open-source components that are licensed under their own terms, including the MIT License. Those notices are included with the files and are not changed by this licence.",
                "SEO Agent runs inside Claude Code, which needs your own account with Anthropic and is subject to Anthropic's terms and charges. Optional data sources you connect, such as Google APIs, Moz or Bing Webmaster Tools, are subject to their own terms. SEO Agent is not affiliated with or endorsed by Anthropic.",
            ]),
            ("Refunds and cancellation", [
                "SEO Agent Pro is supplied as soon as you subscribe. By subscribing, you ask for it to be supplied straight away and you agree that you lose your right to cancel a payment once your licence key is made available. You can still cancel the subscription at any time to stop future payments.",
                f'Refunds are otherwise at our discretion. See the <a href="/refunds/" class="{LINK}">refund policy</a>. When a refund is made, the licence key is revoked. Your statutory rights, including if Pro is faulty or not as described, are not affected.',
            ]),
            ("No guarantees of results", [
                "SEO Agent identifies issues and recommends improvements. It cannot guarantee rankings, traffic, indexing or AI citations, which depend on search engines and many other factors. Check important findings before acting on them.",
                "The software is provided as it is. We do not promise that it will be error free or work with every website.",
            ]),
            ("Our liability", [
                "Nothing in these terms limits liability for death or personal injury caused by negligence, for fraud, or for anything else that cannot be limited by law. Your statutory rights as a consumer are not affected.",
                "Otherwise, our total liability to you is limited to the amount you paid for SEO Agent Pro in the 12 months before the claim. We are not responsible for indirect or consequential loss, or for business losses such as lost profit or lost clients.",
            ]),
            ("Changes and law", [
                "We may update these terms from time to time. We will tell you about important changes before they apply to your subscription.",
                "These terms are governed by the law of England and Wales. If you live elsewhere in the UK or in another country, you keep any consumer protections that the law of your home country gives you.",
            ]),
        ],
    )


def refunds_page():
    return legal_page(
        "/refunds/", "Refund policy", "Refund policy",
        "Refunds for SEO Agent Pro are at our discretion. Your statutory rights are not affected.",
        [
            ("Try before you buy", [
                "SEO Agent Pro starts working as soon as you subscribe. Please try SEO Agent Lite for free first to check that it suits you and works with your setup.",
            ]),
            ("Refunds are discretionary", [
                "When you subscribe, you ask for Pro to be supplied straight away and you agree that you lose your right to cancel a payment once your licence key is made available. We do not offer refunds because you have changed your mind or no longer need Pro, but you can cancel at any time to stop future payments.",
                f"We may give a refund in some cases, for example if you were charged twice by mistake. Email <a href=\"mailto:{SUPPORT_EMAIL}\" class=\"{LINK}\">{SUPPORT_EMAIL}</a> with the email address you used at checkout and explain what happened.",
            ]),
            ("Cancelling", ["Cancel any time in the Polar customer portal, which your receipt email links to. Pro keeps working until the end of the period you have paid for. We do not refund part of a month or year."]),
            ("If Pro is faulty", ["If Pro does not work as described, get in touch and we will try to fix it. If we cannot fix it, we will offer a repair, replacement or refund as consumer law requires."]),
            ("How refunds are paid", ["Any refund goes back to your original payment method through Polar, our reseller. Your bank may take a few working days to show it."]),
            ("What happens to your licence", ["When a refund is made, your licence key is revoked and Pro stops working at its next licence check."]),
            ("Your legal rights", ["Nothing in this policy affects your statutory rights as a consumer."]),
        ],
    )


def privacy_page():
    return legal_page(
        "/privacy/", "Privacy policy", "Privacy policy",
        "What personal data SEO Agent collects, why, and your rights over it.",
        [
            ("Who is responsible", [f"The data controller is {SELLER}. Contact: <a href=\"mailto:{SUPPORT_EMAIL}\" class=\"{LINK}\">{SUPPORT_EMAIL}</a>."]),
            ("This website", [
                "This website uses Umami, a privacy-focused analytics service, to count visits, see which pages and links are used and understand where visitors come from. It does not use cookies, does not collect personal data, does not build profiles of individual visitors and does not track you across other sites.",
                "Our hosting provider, IONOS, keeps standard server logs, such as IP addresses and the pages requested, to run and protect the service.",
            ]),
            ("When you buy", [
                "Polar, our reseller and merchant of record, collects your name, email address, billing country and payment details to process your order and meet its tax obligations. Polar handles your payment details; we never see your full card number.",
                "Polar shares with us your name, email address, country and order details. We use them to deliver your licence, provide support, handle refunds and keep the records the law requires.",
            ]),
            ("When you use SEO Agent", [
                "SEO Agent runs on your own computer. Audit results are saved to your computer and are not sent to us.",
                "When it runs, it makes requests to the websites you ask it to audit and to any services you connect yourself, such as Google APIs, Moz or Bing Webmaster Tools. Claude Code sends your prompts and the content it works with to Anthropic under your own Anthropic account.",
                "SEO Agent Pro checks your licence with Polar when you activate it and from time to time afterwards. The check sends your licence key and a label for your computer; it does not send audit data.",
                "SEO Agent Pro fetches its latest instructions from our server, which runs on Cloudflare. Each request sends your licence key and the name of the instruction it needs, never the websites you audit or your reports. We keep daily counts of which commands are used, linked to an anonymous code rather than your key, to see what to improve.",
            ]),
            ("If you request an audit", [
                "If you send an audit request, we receive your name, email address, website address and any message you add. We use them only to run the audit and reply to you. The form is delivered by Web3Forms, which passes your submission to us by email and acts as our processor.",
                "We keep audit requests and the results we send for as long as they are useful for replying to you, and delete them on request.",
            ]),
            ("If you contact us on WhatsApp", [
                "If you message us on WhatsApp, we receive your phone number, your WhatsApp profile name and your messages, and use them only to reply to you. WhatsApp is run by Meta and handles your messages under its own terms and privacy policy.",
            ]),
            ("Legal basis and retention", [
                "We process purchase data to perform our contract with you and to meet legal obligations, such as keeping tax and accounting records. We keep these records for as long as the law requires, usually six years, and support emails for as long as they are useful for helping you.",
            ]),
            ("Your rights", [
                "Under UK data protection law you can ask for a copy of your data, ask us to correct or delete it, or object to how it is used. Email us to make a request.",
                "If you are unhappy with how we handle your data, you can complain to the Information Commissioner's Office at ico.org.uk.",
            ]),
        ],
    )



# ---------------------------------------------------------------- audit request
# The site is static, so the form posts to Web3Forms, which emails each
# submission to the address the access key was registered with. Create a free
# key at web3forms.com and put it in AUDIT_FORM_KEY (or the AUDIT_FORM_KEY env
# var). Access keys are designed to be public.
AUDIT_FORM_ENDPOINT = "https://api.web3forms.com/submit"
AUDIT_FORM_KEY = os.environ.get("AUDIT_FORM_KEY", "692c70f3-b95d-40ab-9354-cf5e1774ecd6")
if AUDIT_FORM_KEY.startswith("REPLACE"):
    print("WARNING: AUDIT_FORM_KEY is not set, so the audit request form will not deliver yet.", file=sys.stderr)

LABEL = "mb-1.5 block text-sm font-medium text-stone-900 dark:text-white"
INPUT = (
    "w-full rounded-lg border border-stone-300 bg-white px-3.5 py-2.5 text-base text-stone-900 "
    "placeholder:text-stone-400 focus:border-ember-500 focus:outline-2 focus:outline-offset-1 focus:outline-ember-500 "
    "dark:border-stone-700 dark:bg-stone-900 dark:text-white dark:placeholder:text-stone-500"
)
WA_BTN_CLS = (
    "hidden cursor-pointer items-center gap-2 rounded-lg border border-stone-200 px-5 py-3 text-sm font-medium "
    "text-stone-700 transition hover:border-stone-400 dark:border-stone-700 dark:text-stone-300 "
    "dark:hover:border-stone-500 [.js_&]:inline-flex"
)


def audit_request_page():
    body = hero(
        "Audit request",
        "Request an SEO audit of your website",
        "Send your website address and Dan will run a full SEO Agent audit himself, then email you the results: a health score, the issues found with the evidence, and a prioritised action plan.",
    )
    form = f"""
        <div class="grid gap-8 lg:grid-cols-5">
          <div class="lg:col-span-3">
            <div id="audit-success" tabindex="-1" hidden class="{CARD} border-emerald-500/40 bg-emerald-500/5 dark:border-emerald-400/30">
              <h3 class="text-lg font-semibold text-stone-900 dark:text-white">Thank you, your request is in</h3>
              <p class="mt-2 {P}">Dan will run the audit and email the results to the address you gave. If you do not hear back in a few working days, check your spam folder or email <a href="mailto:{SUPPORT_EMAIL}" class="{LINK}">{SUPPORT_EMAIL}</a>.</p>
            </div>
            <form id="audit-form" action="{AUDIT_FORM_ENDPOINT}" method="POST" class="{CARD} flex flex-col gap-5">
              <input type="hidden" name="access_key" value="{e(AUDIT_FORM_KEY)}" />
              <input type="hidden" name="from_name" value="SEO Agent website" />
              <input type="hidden" name="subject" value="SEO audit request" />
              <input type="checkbox" name="botcheck" class="hidden" tabindex="-1" autocomplete="off" aria-hidden="true" />
              <div>
                <label for="af-name" class="{LABEL}">Name</label>
                <input id="af-name" name="name" type="text" required autocomplete="name" class="{INPUT}" placeholder="Your name" />
              </div>
              <div>
                <label for="af-website" class="{LABEL}">Website to audit</label>
                <input id="af-website" name="website" type="text" inputmode="url" required autocomplete="url" class="{INPUT}" placeholder="example.com" />
              </div>
              <div>
                <label for="af-email" class="{LABEL}">Email address</label>
                <input id="af-email" name="email" type="email" required autocomplete="email" class="{INPUT}" placeholder="you@example.com" />
              </div>
              <div>
                <label for="af-message" class="{LABEL}">Anything Dan should know <span class="font-normal text-stone-600 dark:text-stone-400">(optional)</span></label>
                <textarea id="af-message" name="message" rows="4" class="{INPUT}" placeholder="Your goals, competitors, pages you are worried about, or what you have already tried."></textarea>
              </div>
              <p id="audit-error" role="alert" hidden class="rounded-lg border border-red-500/40 bg-red-500/5 p-3 text-sm text-red-700 dark:text-red-300">Sorry, that did not send. Please email <a href="mailto:{SUPPORT_EMAIL}" class="{LINK}">{SUPPORT_EMAIL}</a> with your website address, or message Dan on WhatsApp.</p>
              <div class="flex flex-wrap items-center gap-3">
                <button type="submit" id="audit-submit" {BTN}>Request my audit</button>
                <button type="button" data-wa="audit" class="{WA_BTN_CLS}">{WHATSAPP_SVG.replace('h-7 w-7', 'h-4 w-4')}Message on WhatsApp instead</button>
              </div>
              <p class="text-xs {P}">We use your details only to run the audit and reply to you. See the <a href="/privacy/" class="{LINK}">privacy policy</a>.</p>
            </form>
          </div>
          <aside class="{CARD} h-fit lg:col-span-2">
            <h3 class="font-semibold text-stone-900 dark:text-white">What the audit covers</h3>
            <div class="mt-4">{ul([
                "Technical SEO: crawlability, indexing, speed and security",
                "Content quality and on-page SEO",
                "Structured data and AI search readiness",
                "A health score out of 100 with every issue ranked Critical to Low",
                "A phased action plan, with the URLs and values behind each finding",
            ])}</div>
          </aside>
        </div>"""
    body += section("Send your details", form, sid="request")
    body += section(
        "What happens next",
        steps(
            [
                ("You send the form", "It takes a minute. Only the website address is essential."),
                ("Dan runs the audit", "He runs a full SEO Agent audit on your site and checks the findings."),
                ("You get the results by email", "A client-ready report with your health score, the issues found and a prioritised plan."),
                ("Talk it through", "If you want help fixing anything, reply to the email. There is no obligation."),
            ]
        ),
    )
    body += section(
        "Questions",
        faq_list(
            [
                ("Is there a charge?", "Audit requests are free and carry no obligation."),
                ("How long does it take?", "Usually a few working days, depending on the size of the site and how busy Dan is."),
                ("Can I run audits myself?", f'Yes. <a href="/download/" class="{LINK}">SEO Agent Lite</a> is free for small sites, and <a href="/pricing/" class="{LINK}">Pro</a> is a subscription for full audits and branded PDF reports.'),
            ]
        ),
    )
    body += cta(audit_line=False)
    return page(
        "/audit-request/",
        "Request an SEO audit | SEO Agent",
        "Send your website address and get a full SEO audit by email: health score, issues with evidence and a prioritised action plan.",
        "/audit-request/",
        [("/", "Home"), ("/audit-request/", "Request an audit")],
        body,
    )


# ---------------------------------------------------------------- faq
FAQS = [
    ("General", [
        ("What is SEO Agent?", "SEO Agent adds eight SEO commands to Claude Code. They run specialist agents that crawl a site, diagnose technical, content and AI search issues, and return a health score with a prioritised action plan and a client-ready report."),
        ("How much does it cost?", f'Lite is free. Pro is {sub_both()}, and every update is included. See <a href="/pricing/" class="{LINK}">pricing</a>.'),
        ("What is the difference between Lite and Pro?", f'Lite runs Snapshot audits of up to 10 pages and single-page analysis. Pro unlocks all eight commands, full audits of up to 500 pages, every specialist and branded PDF reports. The <a href="/pricing/" class="{LINK}">pricing page</a> compares them side by side.'),
        ("How is SEO Agent different from other Claude SEO tools?", "There are a few SEO toolkits for Claude Code, and most produce raw output that needs tidying before anyone else sees it. SEO Agent is built by an SEO with more than 12 years in the industry, and its audits are designed to be client-ready from the start: evidence for every finding, a clear health score, a prioritised action plan and a branded PDF report. It also keeps the whole job to 8 commands rather than a long menu of overlapping skills."),
        ("Are the audits ready to send to clients?", "Yes, that is what they are built for. Each Pro report opens with an executive summary and health score, every issue is backed by the URLs and values found, and fixes are grouped by priority so a client can see what matters first. The PDF adds charts and a roadmap for presenting."),
        ("Who built SEO Agent?", f'Dan Lowry, an SEO with more than 12 years of experience. The commands, scoring and report structure reflect how audits are actually used with clients. You can find Dan on <a href="https://linkedin.com/in/dan-lowry-seo" target="_blank" rel="noopener noreferrer" class="{LINK}">LinkedIn</a>.'),
        ("Does it replace tools like Ahrefs or Semrush?", "Not entirely. Paid platforms hold large keyword and link databases built over years. SEO Agent is strongest at auditing and diagnosing a site you can crawl, explaining the problems in plain language and turning them into an action plan. Many people use both."),
        ("Can you run an audit for me?", f'Yes. Send your website address through the <a href="/audit-request/" class="{LINK}">audit request form</a> and Dan will run the audit himself and email you the results.'),
        ("Is SEO Agent made by Anthropic?", "No. SEO Agent is an independent product that runs inside Claude Code. It is not affiliated with or endorsed by Anthropic."),
        FAQ_WHY_PRO,
    ]),
    ("White-label reports", [
        FAQ_OWN_BRANDING,
        ("Can I use SEO Agent reports under my own brand?", f'Yes. Pro lets you set your logo, colours and tone of voice once, and every report follows them. See <a href="/white-label/" class="{LINK}">white-label reports</a>.'),
        ("Do reports show the SEO Agent name?", "No. Pro reports carry no SEO Agent credit line."),
    ]),
    ("Buying and licence", [
        *SALE_FAQ,
        ("Is it a subscription?", f"Yes. Pro is {sub_both()} and renews until you cancel. Cancel any time in the Polar customer portal, linked from your receipt email."),
        ("I bought Pro as a one-off. What happens now?", f"Thank you for being an early customer. Email {SUPPORT_EMAIL} and Dan will move you onto the subscription at no cost."),
        ("Can I use it for client work?", "Yes. Your Pro licence covers audits and reports you produce for clients, and the reports are yours."),
        ("How many computers can I use it on?", "Up to 3 computers that you use yourself."),
        ("Do you charge VAT?", f"The price includes any VAT. Polar, our reseller and merchant of record, handles payment and tax and sends your receipt."),
        ("What is the refund policy?", f'Refunds are at our discretion. Pro is a digital product you can use as soon as you buy it, so try Lite for free first to check it suits you. If Pro does not work as described and we cannot fix it, get in touch. See the <a href="/refunds/" class="{LINK}">refund policy</a>.'),
        ("Do I need a GitHub account?", "No. Claude Code installs Pro from a public plugin marketplace, so you need Git on your computer but no GitHub account. Updates arrive automatically."),
    ]),
    ("Audits and scoring", [
        ("How long does an audit take?", "It depends on the size and speed of the site. A Snapshot audit of a small site is usually quick. A Full audit can crawl up to 500 pages with a one second delay between requests, so large sites take longer."),
        ("What does the health score mean?", f"It is a 0 to 100 score weighted across content quality, technical SEO, on-page SEO, schema, performance, AI search readiness and images. It is a way to prioritise work, not a prediction of rankings. See the <a href=\"/commands/audit/\" class=\"{LINK}\">audit page</a> for the weightings."),
        ("What is the difference between a Snapshot and a Full audit?", "A Snapshot reports only the top findings in a short report. A Full audit, in Pro, crawls up to 500 pages and reports everything. Both use the same evidence standard."),
        ("Can I trust the findings?", "Every finding has to name the affected URLs and show the value actually found on the page. Anything that would apply to any site without evidence is cut before the report is written. As with any automated tool, it is worth checking critical findings before acting on them."),
        ("Does it change my website?", "No. It reads the public site and writes files to your own computer only."),
    ]),
    ("Setup and data", [
        ("What do I need to install it?", f"Claude Code and Python 3.10 or later, plus Git for Lite. The full steps are on the <a href=\"/install/\" class=\"{LINK}\">install page</a> for Pro and the <a href=\"/download/\" class=\"{LINK}\">download page</a> for Lite."),
        ("Does it work on Windows?", "Yes. There is a PowerShell installer alongside the macOS and Linux script, and the plugin install works on every platform Claude Code supports."),
        ("Do I need API keys?", "No, the core commands work without any. Free Google, Moz and Bing Webmaster keys add real search data, field Core Web Vitals and richer backlink data in Pro."),
        ("Where does my data go?", f'Audit files are saved on your computer. Requests go to the site being audited and to any services you connect. See the <a href="/privacy/" class="{LINK}">privacy policy</a>.'),
        ("What kinds of sites does it support?", "It detects the business type, such as SaaS, local service, e-commerce, publisher or agency, and adjusts its recommendations. Local SEO checks switch on automatically for location based businesses."),
    ]),
    ("AI search", [
        ("What is generative engine optimisation?", f"GEO is the practice of making content easy for AI search features, such as Google AI Overviews, ChatGPT search and Perplexity, to find, understand and cite. Google's position is that this is still SEO, applied to new surfaces. The <a href=\"/commands/geo/\" class=\"{LINK}\">geo command</a> checks it."),
        ("How is the GEO score worked out?", f'Each page is scored out of 100 for how easily AI tools can answer from it, lift passages from it, trust it and see that it is current. The weights come from published AI search studies. See <a href="/scoring/" class="{LINK}">how scoring works</a>.'),
        ("Do I need an llms.txt file?", "Google has said llms.txt is not needed for its AI features. The geo command reports whether one exists, but does not treat a missing file as a serious problem."),
    ]),
]


def faq_page():
    body = hero("FAQ", "Frequently asked questions", "Answers to the questions people ask most about buying SEO Agent, installing it, running audits and reading the results.")
    for group, items in FAQS:
        body += section(group, faq_list(items))
    body += cta()
    return page(
        "/faq/",
        "SEO Agent FAQ: pricing, licence, audits and setup",
        "Answers to common questions about SEO Agent: pricing, Lite vs Pro, licence and refunds, installation, how audits and the health score work, and data privacy.",
        "/faq/",
        [("/", "Home"), ("/faq/", "FAQ")],
        body,
    )


# ---------------------------------------------------------------- sample audit (site name hidden)
AUDIT_CATS = [
    ("Technical SEO", 45), ("Content quality", 58), ("On-page SEO", 60), ("Schema", 10),
    ("Performance", 38), ("AI search", 48), ("Images", 55),
]
AUDIT_SCORE = 48
SEV = [("Critical", 2, "rose"), ("High", 5, "amber"), ("Medium", 6, "blue"), ("Low", 2, "stone")]
REDACT = '<span class="redact" aria-label="site name hidden">clientwebsite.co.uk</span>'


def tone(v):
    return "bad" if v < 40 else "warn" if v < 65 else "good"


# Fictional agency shown on the homepage PDF mock-up, to show white-labelling at work.
SAMPLE_AGENCY = "Example Agency"


def sample_audit_card():
    bars = "".join(
        f'<div class="grid grid-cols-[7.5rem_1fr_2rem] items-center gap-3 text-xs"><span class="text-stone-600 dark:text-stone-400">{n}</span><span class="h-1.5 overflow-hidden rounded-full bg-stone-200 dark:bg-stone-800"><span class="score-bar tone-{tone(v)} block h-full rounded-full" style="--w:{v}%"></span></span><span class="text-right font-mono text-stone-700 dark:text-stone-300">{v}</span></div>'
        for n, v in AUDIT_CATS
    )
    sev_tiles = "".join(
        f'<div class="rounded-lg bg-{c}-500/10 py-2"><p class="font-medium text-{c}-700 tabular-nums dark:text-{c}-300">{n}</p><p class="text-stone-600 dark:text-stone-400">{label}</p></div>'
        for label, n, c in SEV
    )
    return f'''<div class="report-card rounded-2xl border border-stone-200 bg-white p-6 shadow-[0_8px_24px_rgba(0,0,0,0.06)] dark:border-stone-800 dark:bg-stone-900 dark:shadow-none">
            <div class="flex items-start justify-between gap-4">
              <div><p class="text-xs text-stone-600 dark:text-stone-400">SEO audit</p><p class="mt-1 font-medium text-stone-900 dark:text-white">{REDACT}</p><p class="text-xs text-stone-600 dark:text-stone-400">Events company · Full audit · 40 pages checked</p></div>
              <div class="relative h-24 w-24 shrink-0">
                <svg viewBox="0 0 100 100" class="h-24 w-24 -rotate-90" aria-hidden="true"><circle cx="50" cy="50" r="42" fill="none" stroke-width="9" class="stroke-stone-200 dark:stroke-stone-800"/><circle cx="50" cy="50" r="42" fill="none" stroke-width="9" stroke-linecap="round" class="score-ring stroke-amber-500" pathLength="100" style="--score:{AUDIT_SCORE}"/></svg>
                <span class="absolute inset-0 flex flex-col items-center justify-center"><span class="score-count text-2xl font-medium text-stone-900 tabular-nums dark:text-white" data-target="{AUDIT_SCORE}">{AUDIT_SCORE}</span><span class="text-[11px] text-stone-600 dark:text-stone-400">/ 100</span></span>
              </div>
            </div>
            <div class="mt-6 flex flex-col gap-2.5">{bars}</div>
            <div class="mt-6 grid grid-cols-4 gap-2 text-center text-xs">{sev_tiles}</div>
            <p class="mt-4 text-xs text-stone-600 dark:text-stone-400">Test audit of a live site, September 2026. Site name hidden.</p>
          </div>'''


# ---------------------------------------------------------------- white-label cover gallery
# The same audit cover restyled for made-up brands, to show how far a brand profile can take a report.
# Agency names and logos are fake and blurred. Layout and palette come from the wl-* classes in style.css.
WL_MARKS = {
    "seo": '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="2" y="2" width="20" height="20" rx="6" fill="var(--wl-accent)"/><path d="m8 9 3 3-3 3m5 0h4" stroke="#fff" stroke-width="2" fill="none" stroke-linecap="round"/></svg>',
    "crest": '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 2 21 6v6c0 5-4 9-9 10-5-1-9-5-9-10V6l9-4Z" fill="var(--wl-accent)"/><path d="M12 7v10M7 12h10" stroke="var(--wl-on-accent)" stroke-width="1.6"/></svg>',
    "dot": '<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="10" fill="none" stroke="var(--wl-accent)" stroke-width="3"/><circle cx="12" cy="12" r="4" fill="var(--wl-ink)"/></svg>',
    "diamond": '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 1 23 12 12 23 1 12Z" fill="var(--wl-accent)"/><path d="M12 6 18 12 12 18 6 12Z" fill="var(--wl-bg)"/></svg>',
    "bars": '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="2" y="10" width="5" height="12" rx="2" fill="var(--wl-accent)"/><rect x="9.5" y="5" width="5" height="17" rx="2" fill="var(--wl-accent2)"/><rect x="17" y="2" width="5" height="20" rx="2" fill="var(--wl-ink)"/></svg>',
    "bloom": '<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="8" cy="8" r="6" fill="var(--wl-accent)" opacity=".85"/><circle cx="16" cy="8" r="6" fill="var(--wl-accent2)" opacity=".85"/><circle cx="12" cy="16" r="6" fill="var(--wl-ring)" opacity=".85"/></svg>',
}

WL_COVERS = [
    {"name": "No brand set", "note": "The clean default design", "layout": "band", "mark": "seo", "wordmark": "SEO Agent",
     "vars": {"bg": "#ffffff", "ink": "#0b1220", "muted": "#64748b", "line": "#e2e8f0", "accent": "#0f766e", "accent2": "#14b8a6", "on-accent": "#ffffff", "ring": "#0f766e", "track": "#e2e8f0", "deco": "linear-gradient(135deg, #0b1220, #0f766e)", "font": "var(--font-sans)"}},
    {"name": "Boutique", "note": "Serif type and a side panel", "layout": "side", "mark": "crest",
     "vars": {"bg": "#fbf7f0", "ink": "#4a1426", "muted": "#8a6f62", "line": "#e8dccb", "accent": "#c8a253", "accent2": "#7a1f3d", "on-accent": "#7a1f3d", "ring": "#c8a253", "track": "rgb(255 255 255 / 0.18)", "deco": "#7a1f3d", "font": "Georgia, 'Times New Roman', serif"}},
    {"name": "Studio", "note": "Minimal, mono and one sharp accent", "layout": "mini", "mark": "dot",
     "vars": {"bg": "#ffffff", "ink": "#111111", "muted": "#6b6b6b", "line": "#111111", "accent": "#2b59ff", "accent2": "#2b59ff", "on-accent": "#ffffff", "ring": "#2b59ff", "track": "#ececec", "deco": "#2b59ff", "font": "ui-monospace, 'SF Mono', Menlo, Consolas, monospace"}},
    {"name": "Executive", "note": "Dark cover with gold detail", "layout": "dark", "mark": "diamond",
     "vars": {"bg": "#0e1726", "ink": "#f5f1e6", "muted": "#a9b1c2", "line": "rgb(212 175 55 / 0.35)", "accent": "#d4af37", "accent2": "#d4af37", "on-accent": "#0e1726", "ring": "#d4af37", "track": "rgb(255 255 255 / 0.12)", "deco": "radial-gradient(70% 45% at 50% 0%, rgb(212 175 55 / 0.22), transparent 70%)", "font": "var(--font-sans)"}},
    {"name": "Bold", "note": "Big shapes and warm colours", "layout": "bold", "mark": "bars",
     "vars": {"bg": "#fff4ec", "ink": "#1d1d1f", "muted": "#6e5b52", "line": "#f3d3c2", "accent": "#ff5a36", "accent2": "#ffc53d", "on-accent": "#ffffff", "ring": "#ffffff", "track": "rgb(255 255 255 / 0.3)", "deco": "#ff5a36", "font": "'Arial Black', 'Helvetica Neue', Arial, sans-serif"}},
    {"name": "Soft", "note": "Pastel gradient and rounded cards", "layout": "soft", "mark": "bloom",
     "vars": {"bg": "linear-gradient(160deg, #ede9fe, #e0f2fe 55%, #dcfce7)", "ink": "#312e81", "muted": "#6366a0", "line": "#e4e2f5", "accent": "#8b5cf6", "accent2": "#38bdf8", "on-accent": "#ffffff", "ring": "#10b981", "track": "#e9e7f7", "deco": "#ffffff", "font": "'Trebuchet MS', 'Avenir Next', var(--font-sans)"}},
]


def wl_cover(cv, n):
    style = ";".join(f"--wl-{k}:{v}" for k, v in cv["vars"].items())
    swatches = [cv["vars"][k] for k in ("accent2", "accent", "ink")]
    if cv.get("wordmark"):
        # No brand set: the small SEO Agent wordmark the default design uses, left readable.
        word, logo_label, by = cv["wordmark"], f'{cv["wordmark"]} wordmark', ""
        word_html = f"<span>{e(word)}</span>"
    else:
        logo_label = "Made-up agency logo, blurred"
        word_html = '<span class="wl-blur" aria-hidden="true">Agency name</span>'
        by = '<span>Prepared by <span class="wl-blur" aria-hidden="true">Agency name</span></span>'
    ring = (
        '<svg viewBox="0 0 100 100" aria-hidden="true"><circle cx="50" cy="50" r="42" fill="none" stroke="var(--wl-track)" stroke-width="9"/>'
        f'<circle cx="50" cy="50" r="42" fill="none" stroke="var(--wl-ring)" stroke-width="9" stroke-linecap="round" pathLength="100" stroke-dasharray="{AUDIT_SCORE} 100" transform="rotate(-90 50 50)"/></svg>'
    )
    return f"""<figure class="wl-slide" role="group" aria-roledescription="slide" aria-label="{n} of {len(WL_COVERS)}: {e(cv['name'])}">
            <div class="wl-sheet" role="img" aria-label="Example report cover in the {e(cv['name'])} style: health score {AUDIT_SCORE} out of 100, 15 issues found, 2 critical, 40 pages checked. Agency and site names are hidden."><div class="wl-cover wl-{cv['layout']}" style="{style}">
              <div class="wl-deco" aria-hidden="true"></div><div class="wl-deco2" aria-hidden="true"></div>
              <div class="wl-logo" role="img" aria-label="{e(logo_label)}">{WL_MARKS[cv['mark']]}{word_html}</div>
              <div class="wl-title"><p class="wl-kicker">SEO audit report</p><p class="wl-site"><span class="wl-blur" aria-label="site name hidden">clientwebsite.co.uk</span></p><p class="wl-date">Full audit · 30 September 2026</p></div>
              <div class="wl-score">{ring}<p><b>{AUDIT_SCORE}</b><span>Health score</span></p></div>
              <div class="wl-stats"><div><b>15</b><span>issues found</span></div><div><b>2</b><span>critical</span></div><div><b>40</b><span>pages checked</span></div></div>
              <div class="wl-foot">{by}<span>Confidential</span></div>
            </div></div>
            <figcaption class="mt-3 flex items-center justify-between gap-3 text-sm"><span><span class="block font-medium text-stone-900 dark:text-white">{e(cv['name'])}</span><span class="block text-xs text-stone-600 dark:text-stone-400">{e(cv['note'])}</span></span><span class="flex shrink-0 gap-1" aria-hidden="true">{"".join(f'<i class="h-3.5 w-3.5 rounded-full ring-1 ring-stone-900/10 dark:ring-white/20" style="background:{sw}"></i>' for sw in swatches)}</span></figcaption>
          </figure>"""


def brand_gallery():
    slides = "".join(wl_cover(cv, n) for n, cv in enumerate(WL_COVERS, 1))
    arrow = lambda d, label, path: f'<button type="button" class="wl-nav flex h-11 w-11 items-center justify-center rounded-full border border-stone-200 text-stone-600 transition hover:border-stone-400 disabled:opacity-40 dark:border-stone-700 dark:text-stone-300 dark:hover:border-stone-500" data-dir="{d}" aria-label="{label}"><svg class="h-4 w-4" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true"><path d="{path}"/></svg></button>'
    return f"""<div class="wl-gallery" aria-roledescription="carousel" aria-label="Example report covers in different brands">
          <div class="wl-track" tabindex="0">{slides}</div>
          <div class="mt-2 flex items-center justify-between gap-4">
            <p class="text-xs text-stone-600 dark:text-stone-400">Illustrative covers from one audit, for made-up agencies. Names and logos are blurred.</p>
            <div class="flex shrink-0 gap-2">{arrow(-1, "Previous cover", "M10 3 5 8l5 5")}{arrow(1, "Next cover", "m6 3 5 5-5 5")}</div>
          </div>
        </div>"""


# ---------------------------------------------------------------- homepage bento, compare slider and receipt
# Small dark "screens" that sketch what each command produces. Decorative, so hidden from screen readers.
# .bva elements animate once when the visual scrolls into view (style.css), --d is the delay in ms.
BV = "bv flex h-32 flex-col justify-center gap-1 overflow-hidden rounded-lg border border-white/10 bg-stone-950 px-4 font-mono text-[11px] leading-5 text-stone-300"
BV_OK = '<span class="text-[#4cc38a]">✓</span>'
BV_BAD = '<span class="text-[#ff8f8f]">✗</span>'


def bento_visual(slug):
    if slug == "audit":
        bars = "".join(
            f'<div class="{"hidden lg:grid" if i > 3 else "grid"} grid-cols-[1fr_1.5rem] items-center gap-2 sm:grid-cols-[6.75rem_1fr_1.5rem]"><span class="hidden truncate text-stone-400 sm:block">{n}</span><span class="h-1.5 overflow-hidden rounded-full bg-white/10"><span class="score-bar tone-{tone(v)} block h-full rounded-full" style="--w:{v}%"></span></span><span class="text-right text-stone-200">{v}</span></div>'
            for i, (n, v) in enumerate(AUDIT_CATS)
        )
        return f"""<div class="{BV} report-card flex-row items-center gap-5 lg:h-auto lg:min-h-64 lg:flex-1 lg:px-6" aria-hidden="true">
            <div class="relative h-24 w-24 shrink-0 lg:h-28 lg:w-28">
              <svg viewBox="0 0 100 100" class="h-full w-full -rotate-90"><circle cx="50" cy="50" r="42" fill="none" stroke="rgb(255 255 255 / 0.12)" stroke-width="9"/><circle cx="50" cy="50" r="42" fill="none" stroke="#f59e0b" stroke-width="9" stroke-linecap="round" class="score-ring" pathLength="100" style="--score:{AUDIT_SCORE}"/></svg>
              <span class="absolute inset-0 flex flex-col items-center justify-center"><span class="score-count font-sans text-2xl font-medium text-white tabular-nums" data-target="{AUDIT_SCORE}">{AUDIT_SCORE}</span><span class="text-stone-400">/ 100</span></span>
            </div>
            <div class="flex min-w-0 flex-1 flex-col gap-1.5">{bars}</div>
          </div>"""
    if slug == "analyse":
        rows = [(BV_OK, "title", "54 chars"), (BV_BAD, "canonical", "missing"), (BV_OK, "h1", "1 found"), (BV_BAD, "schema", "none")]
        inner = "".join(f'<p class="bva bva-fade grid grid-cols-[1rem_5rem_1fr]" style="--d:{i * 140}">{m}<span>{k}</span><span class="text-stone-400">{v}</span></p>' for i, (m, k, v) in enumerate(rows))
        return f'<div class="{BV}" aria-hidden="true">{inner}</div>'
    if slug == "content":
        cols = [("Exp", 72, "good"), ("Expt", 46, "warn"), ("Auth", 58, "warn"), ("Trust", 84, "good")]
        inner = "".join(f'<div class="flex h-full flex-1 flex-col items-center justify-end gap-1"><i class="bva bva-rise tone-{t} block w-full rounded-sm" style="height:{h}%;--d:{i * 120}"></i><span class="text-stone-400">{n}</span></div>' for i, (n, h, t) in enumerate(cols))
        return f'<div class="{BV} flex-row items-end gap-3 py-3" aria-hidden="true">{inner}</div>'
    if slug == "local":
        dots = []
        for y in range(5):
            for x in range(5):
                d = max(abs(x - 2), abs(y - 2))
                colour = "bg-ember-500" if d == 0 else "bg-[#3fa877]" if d == 1 else "bg-[#e5484d]" if abs(x - 2) == abs(y - 2) else "bg-[#f59e0b]"
                dots.append(f'<i class="bva bva-pop block h-2.5 w-2.5 rounded-full {colour}" style="--d:{d * 180 + (x + y) * 25}"></i>')
        return f'<div class="{BV} flex-row items-center gap-4" aria-hidden="true"><div class="grid shrink-0 grid-cols-5 gap-1.5">{"".join(dots)}</div><div class="min-w-0"><p>Map pack</p><p class="text-stone-400">5 × 5 grid</p></div></div>'
    if slug == "geo":
        rows = [("AI Overviews", True), ("ChatGPT search", False), ("Perplexity", True), ("Copilot", False)]
        chip = lambda ok: f'<span class="rounded px-1.5 {"bg-[#3fa877]/20 text-[#7fdcae]" if ok else "bg-white/10 text-stone-300"}">{"cited" if ok else "not cited"}</span>'
        inner = "".join(f'<p class="bva bva-fade flex items-center justify-between gap-3" style="--d:{i * 140}"><span class="truncate">{n}</span>{chip(ok)}</p>' for i, (n, ok) in enumerate(rows))
        return f'<div class="{BV} sm:grid sm:grid-cols-2 sm:content-center sm:gap-x-8 sm:gap-y-2" aria-hidden="true">{inner}</div>'
    if slug == "backlinks":
        nodes = [(14, 16, 0), (106, 14, 0), (112, 58, 1), (62, 72, 0), (10, 60, 0), (60, 8, 0)]
        lines = "".join(f'<line x1="60" y1="40" x2="{x}" y2="{y}" pathLength="1" class="bva bva-draw" style="--d:{i * 110}" stroke="{"#e5484d" if bad else "#78716c"}" stroke-width="1.5"/>' for i, (x, y, bad) in enumerate(nodes))
        outer = "".join(f'<circle cx="{x}" cy="{y}" r="4.5" class="bva bva-pop" style="--d:{i * 110 + 250}" fill="{"#e5484d" if bad else "#d6d3d1"}"/>' for i, (x, y, bad) in enumerate(nodes))
        return f'<div class="{BV} flex-row items-center gap-4" aria-hidden="true"><svg viewBox="0 0 122 80" class="h-16 w-24 shrink-0">{lines}{outer}<circle cx="60" cy="40" r="7" fill="#ff6a3d"/></svg><div class="min-w-0 whitespace-nowrap"><p>6 links</p><p class="text-[#ff8f8f]">1 toxic</p></div></div>'
    if slug == "strategy":
        rows = [("Week 1", 0, 28, "#e5484d"), ("Weeks 2-3", 22, 34, "#f59e0b"), ("Month 2", 50, 34, "#3b82f6"), ("Ongoing", 78, 22, "#3fa877")]
        inner = "".join(f'<p class="grid grid-cols-[4.75rem_1fr] items-center gap-2"><span class="text-stone-400">{n}</span><span><i class="bva bva-grow block h-2 rounded-sm" style="margin-left:{o}%;width:{w}%;background:{col};--d:{i * 150}"></i></span></p>' for i, (n, o, w, col) in enumerate(rows))
        return f'<div class="{BV} gap-1.5" aria-hidden="true">{inner}</div>'
    # google
    return f'<div class="{BV} gap-2" aria-hidden="true"><p class="flex justify-between"><span>Search Console</span><span class="text-stone-400">clicks</span></p><svg viewBox="0 0 200 50" preserveAspectRatio="none" class="h-12 w-full"><path d="M0 42 L22 38 L44 40 L66 30 L88 33 L110 22 L132 26 L154 14 L176 17 L200 6" pathLength="1" class="bva bva-draw" style="--d:100" fill="none" stroke="#ff6a3d" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" vector-effect="non-scaling-stroke"/></svg></div>'


def bento_commands():
    """Homepage commands as a bento grid: a side-scrolling row on phones, a tiled grid from sm up."""
    order = ["audit", "analyse", "content", "local", "backlinks", "geo", "strategy", "google"]
    span = {"audit": "sm:col-span-2 lg:row-span-2", "geo": "sm:col-span-2"}
    tiles = "".join(
        f"""<li class="flex w-[82%] shrink-0 snap-start sm:w-auto {span.get(slug, "")}" style="--i:{i}"><a href="/commands/{slug}/" class="bento-tile flex w-full flex-col gap-4 rounded-2xl border border-stone-200 bg-white p-4 transition-[border-color,transform,box-shadow] duration-200 hover:-translate-y-0.5 hover:border-ember-500/60 hover:shadow-[0_12px_28px_-12px_rgba(28,25,23,0.25)] sm:p-5 dark:border-stone-800 dark:bg-stone-900 dark:hover:shadow-none {FOCUS}">
          {bento_visual(slug)}
          <span class="flex flex-1 flex-col items-start gap-1.5 {"lg:flex-none" if slug == "audit" else ""}"><span class="font-mono text-sm text-stone-900 dark:text-white">{e(BY_SLUG[slug]["cmd"])}</span><span class="text-sm {P}">{e(BY_SLUG[slug]["short"])}</span><span class="mt-auto pt-1.5">{tier_tag(BY_SLUG[slug], small=True)}</span></span>
        </a></li>"""
        for i, slug in enumerate(order)
    )
    return f"""<ul class="bento -mx-6 flex snap-x snap-mandatory gap-4 overflow-x-auto px-6 pb-3 sm:mx-0 sm:grid sm:grid-cols-2 sm:overflow-visible sm:px-0 sm:pb-0 lg:grid-cols-4" tabindex="0" aria-label="The eight commands">{tiles}</ul>
        <p class="mt-3 text-xs text-stone-600 dark:text-stone-400">Illustrative previews. Real output reports what is found on your site.</p>"""


def compare_slider():
    """One finding shown two ways. A range input drives --pos (main.js), so it works by keyboard and touch."""
    sev = lambda label, colour: f'<span class="rounded px-1.5 py-0.5 font-mono text-[11px] {colour}">{label}</span>'
    label = "absolute top-3 rounded-full px-2.5 py-0.5 font-mono text-[11px]"
    raw_lines = [
        "## SEO audit summary", "",
        "- Your robots.txt file may have issues.", "  Consider reviewing it.",
        "- Some pages have duplicate titles.", "  Unique titles are a best practice.",
        "- Consider adding canonical tags.",
        "- Improve page speed for better rankings.",
        "- Add schema markup where relevant.", "",
        "Overall: needs improvement.",
    ]
    raw = "".join(f'<p class="min-h-6">{e(l)}</p>' for l in raw_lines)
    code_cls = "mt-2 block rounded bg-stone-100 px-2 py-1 font-mono text-[11px] text-stone-800 dark:bg-stone-800 dark:text-stone-200"
    return f"""<figure class="compare lg:order-first" style="--pos:38%">
            <div class="compare-stage relative h-[27rem] overflow-hidden lg:h-[24rem] rounded-2xl border border-stone-200 shadow-[0_8px_24px_rgba(0,0,0,0.06)] select-none dark:border-stone-800 dark:shadow-none">
              <div class="absolute inset-0 bg-stone-100 px-5 pt-12 font-mono text-xs leading-6 text-stone-600 dark:bg-stone-950 dark:text-stone-400">
                <span class="{label} left-3 bg-stone-200 text-stone-700 dark:bg-stone-800 dark:text-stone-300">Typical raw output</span>
                {raw}
              </div>
              <div class="compare-pro absolute inset-0 bg-white px-5 pt-12 text-sm dark:bg-stone-900">
                <span class="{label} right-3 bg-ember-500 text-stone-950">SEO Agent Pro</span>
                <div class="rounded-xl border border-stone-200 p-4 dark:border-stone-700">
                  <p class="flex flex-wrap items-center gap-2 font-medium text-stone-900 dark:text-white">{sev("Critical", "bg-rose-500/15 text-rose-800 dark:text-rose-300")}robots.txt serves the homepage</p>
                  <code class="{code_cls}">GET /robots.txt → 200 · text/html</code>
                  <p class="mt-2 text-[13px] leading-5 {P}"><b class="font-medium text-stone-900 dark:text-white">Impact</b> Search engines receive a web page instead of crawl rules, so nothing points to the 246-URL sitemap.</p>
                  <p class="mt-1.5 text-[13px] leading-5 {P}"><b class="font-medium text-stone-900 dark:text-white">Fix</b> Serve a plain-text robots.txt that references /sitemap.xml.</p>
                </div>
                <div class="mt-3 rounded-xl border border-stone-200 p-4 dark:border-stone-700">
                  <p class="flex flex-wrap items-center gap-2 font-medium text-stone-900 dark:text-white">{sev("High", "bg-amber-500/20 text-amber-900 dark:text-amber-300")}One title shared by 9 pages</p>
                  <code class="{code_cls}">"Gallery | Corporate Events…" ×9</code>
                  <p class="mt-2 text-[13px] leading-5 {P}"><b class="font-medium text-stone-900 dark:text-white">Fix</b> Write a unique title and description for each gallery.</p>
                </div>
              </div>
              <input type="range" min="0" max="100" value="38" class="compare-range" aria-label="Compare typical raw output with an SEO Agent Pro finding" />
              <div class="compare-handle" aria-hidden="true"><span><svg class="h-4 w-4" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><path d="M6 4 2.5 8 6 12M10 4l3.5 4L10 12"/></svg></span></div>
            </div>
            <figcaption class="mt-3 text-xs text-stone-600 dark:text-stone-400">Illustrative. Drag the handle to compare the same findings written two ways.</figcaption>
          </figure>"""


def findings_ticker():
    """Two rows of findings and fixes drifting in opposite directions. Decorative: the same findings are
    in the report sections, so the strip is hidden from screen readers. Each row holds its items twice
    so the loop is seamless."""
    chip = {"Critical": "bg-rose-500/20 text-rose-300", "High": "bg-amber-500/20 text-amber-300", "Medium": "bg-blue-500/20 text-blue-300"}
    found = [
        ("Critical", "robots.txt serves the homepage"), ("High", "One title shared by 9 pages"), ("Medium", "28 images with no width or height"),
        ("Critical", "No canonical tags on 40 pages"), ("High", "Internal links mix http and https"), ("Medium", "Share image URL is missing https://"),
        ("High", "No LocalBusiness schema"), ("Medium", "11 thin pages"),
    ]
    fixes = [
        "Serve a plain-text robots.txt", "Write a unique title for each gallery", "Add width and height to images", "Add a self-referencing canonical",
        "Point every internal link at https://www", "Add LocalBusiness schema", "Compress 2.8 MB of images", "Re-audit monthly",
    ]
    row1 = "".join(f'<span><i class="rounded px-1.5 not-italic {chip[sv]}">{sv}</i>{e(t)}</span>' for sv, t in found)
    row2 = "".join(f'<span><i class="text-[#4cc38a] not-italic">✓</i>{e(t)}</span>' for t in fixes)
    return f"""
      <div class="ticker" aria-hidden="true">
        <div class="ticker-row"><div>{row1}</div><div>{row1}</div></div>
        <div class="ticker-row"><div>{row2}</div><div>{row2}</div></div>
      </div>"""


def integration_hub():
    """Homepage integrations as a hub: tool logos wired into the SEO Agent mark, with data pulsing inwards.
    The diagram is decorative; the list beside it carries the names and descriptions."""
    spots = [(64, 84), (336, 84), (64, 300), (336, 300)]
    lines, pulses, nodes, rows = [], [], [], []
    for i, (x, (px, py)) in enumerate(zip(INTEGRATIONS, spots)):
        src = next((f'/assets/integrations/{x["logo"]}.{ext}' for ext in ("svg", "png") if os.path.exists(os.path.join(SRC, "public", "assets", "integrations", f'{x["logo"]}.{ext}'))), "")
        img = lambda size: f'<img src="{src}" alt="" width="{size}" height="{size}" loading="lazy" class="object-contain" style="width:{size}px;height:{size}px">' if src else ""
        lines.append(f'<line class="hub-line" data-hub="{i}" x1="{px}" y1="{py}" x2="200" y2="200"/>')
        pulses += [f'<circle class="hub-pulse" cx="{px}" cy="{py}" r="3.5" style="--tx:{200 - px}px;--ty:{200 - py}px;--d:{i * 450 + k * 1300}"/>' for k in range(2)]
        nodes.append(f'<div class="hub-node absolute flex -translate-x-1/2 -translate-y-7 flex-col items-center gap-1.5" data-hub="{i}" style="left:{px / 4}%;top:{py / 4}%"><span class="flex h-14 w-14 items-center justify-center rounded-xl bg-white shadow-[0_6px_16px_rgba(28,25,23,0.12)] ring-1 ring-stone-900/10 transition-transform duration-200 dark:shadow-none">{img(34)}</span><span class="text-xs font-medium whitespace-nowrap text-stone-900 dark:text-white">{e(x["name"])}</span></div>')
        rows.append(f'<li class="hub-row -mx-3 flex gap-4 rounded-xl p-3 transition-colors" data-hub="{i}"><span class="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-white ring-1 ring-stone-900/10 dark:ring-white/10">{img(24)}</span><div><div class="flex flex-wrap items-center gap-x-3 gap-y-1"><h3 class="font-medium text-stone-900 dark:text-white">{e(x["name"])}</h3><span class="{BADGE}">{e(x["badge"])}</span></div><p class="mt-1 text-sm {P}">{e(x["short"])}</p></div></li>')
    return f"""<div class="grid items-center gap-x-16 gap-y-10 lg:grid-cols-2">
          <div>
            <p class="{EYEBROW}">Works with your SEO stack</p>
            <h2 class="mt-4 {H_SECTION}">Plug in the tools you already use</h2>
            <p class="mt-5 text-lg {P}">Use the crawler and data tools your team already pays for. Crawl faster, use less of Claude's context and put trusted data in front of the client.</p>
            <ul class="mt-6 flex flex-col gap-1">{"".join(rows)}</ul>
            <p class="mt-2 text-sm"><a href="/integrations/" class="inline-block py-3.5 {LINK}">See how the integrations work</a></p>
          </div>
          <div class="hub relative mx-auto aspect-square w-full max-w-md lg:order-first" aria-hidden="true">
            <svg viewBox="0 0 400 400" class="absolute inset-0 h-full w-full" fill="none">
              <circle class="hub-ring" cx="200" cy="200" r="70"/><circle class="hub-ring hub-ring-2" cx="200" cy="200" r="124"/>
              {"".join(lines)}{"".join(pulses)}
            </svg>
            <div class="hub-core absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2">{MARK_SVG.format(cls="h-[4.5rem] w-[4.5rem] rounded-2xl ring-1 ring-white/15")}</div>
            {"".join(nodes)}
          </div>
        </div>"""


def receipt_card(buy_href="/pricing/#buy"):
    """Pro as a till receipt. Paper stays white in both themes, so no dark: classes inside it."""
    row = lambda k, v, cls="": f'<p class="flex justify-between gap-4 {cls}"><span>{k}</span><span class="tabular-nums">{v}</span></p>'
    rule = '<div class="my-3 border-t border-dashed border-stone-400" aria-hidden="true"></div>'
    items = "".join(
        f'<li class="flex gap-2"><span aria-hidden="true">+</span><span>{i}</span></li>'
        for i in [
            "All 8 commands and every mode",
            "Full audits of up to 500 pages",
            "PDF reports in your own branding",
            "Use it for client work",
            "Up to 3 of your computers",
            "Direct access to Dan, the creator",
        ]
    )
    return f"""<div class="receipt-wrap relative mx-auto w-full max-w-sm">
        <div class="receipt-slot" aria-hidden="true"></div>
        <div class="receipt-clip"><div class="receipt-swing relative">
        <div class="receipt flex flex-col bg-white px-7 pt-7 pb-9 font-mono text-[13px] leading-6 text-stone-700">
          <p class="flex items-center gap-2 font-semibold tracking-[0.12em] text-stone-950">{MARK_SVG.format(cls="h-6 w-6 rounded-md")}SEO AGENT</p>
          <p class="mt-1 text-xs text-stone-600">claudeseo.co.uk</p>
          {rule}
          <h3 class="flex justify-between gap-4 font-semibold text-stone-950"><span>1 x SEO Agent Pro</span><span class="tabular-nums">{monthly()}</span></h3>
          <ul class="mt-1 flex flex-col text-xs leading-5 text-stone-600">{items}</ul>
          {rule}
          {row("Billing", "monthly")}
          {row("Updates", "automatic")}
          {row("VAT", "included")}
          {rule}
          {row("TOTAL", monthly(), "text-xl font-semibold text-stone-950")}
          <p class="text-xs text-stone-600">Per month. Or {yearly()} a year. Cancel any time.</p>
          <a href="{buy_href}" {BTN.replace('px-5', 'px-5 text-center mt-6 font-sans')}>See Pro pricing</a>
          <div class="receipt-barcode mt-6" aria-hidden="true"></div>
        </div>
        <div class="stamp" aria-hidden="true"><span class="text-[10px] font-semibold tracking-[0.02em]">CANCEL</span><span class="text-[8px] tracking-[0.1em]">ANY TIME</span></div>
        </div></div>
      </div>"""


# ---------------------------------------------------------------- home
def home_page():
    def intro(label, title, lead="", center=False, title_html=None):
        """Mono prompt label, serif headline and an optional lead, as each homepage section opens."""
        box = "mx-auto items-center text-center" if center else ""
        lead_html = f'<p class="mt-5 max-w-2xl text-lg {P}">{lead}</p>' if lead else ""
        return f'<div class="mb-12 flex flex-col {box}"><p class="{EYEBROW}">{e(label)}</p><h2 class="mt-4 max-w-3xl {H_SECTION}">{title_html or e(title)}</h2>{lead_html}</div>'

    # Large faint serif numerals on panels, as on a printed spec sheet.
    numeral = lambda n, size="text-6xl": f'<span class="font-display {size} leading-none text-ember-200 tabular-nums dark:text-ember-900" aria-hidden="true">{n:02d}</span>'

    body = f"""
      <section class="relative isolate flex flex-col items-center pt-20 pb-24 text-center sm:pt-28">
        <canvas id="snake-canvas" class="pointer-events-none absolute inset-y-0 left-1/2 -z-10 h-full w-screen -translate-x-1/2 [mask-image:linear-gradient(to_bottom,#000_40%,transparent_85%)]" aria-hidden="true"></canvas>
        <p class="{EYEBROW}">SEO audits in Claude Code</p>\n        <h1 class="mt-6 max-w-4xl font-display text-5xl leading-[1.02] font-normal tracking-[-0.02em] text-balance text-stone-950 sm:text-7xl lg:text-[5.5rem] dark:text-white">Your SEO team, in the terminal</h1>
        <p class="mt-6 max-w-xl text-lg leading-8 text-stone-600 dark:text-stone-400">Eight Claude Code commands that audit a website from your own computer, covering technical SEO, content and AI search, and write it all up as a scored report ready for a client</p>
        <div class="mt-8 flex flex-wrap items-center justify-center gap-3">
          <a href="/pricing/" {BTN}>{get_pro_label("Get Pro")}</a>
          <a href="/download/" {BTN2}>Try Lite free</a>
        </div><p class="sale-glow mt-6 rounded-2xl bg-ember-300 px-5 py-2.5 text-sm font-medium text-stone-950 sm:rounded-full">SEO Agent Pro is now <b class="font-semibold">{monthly()} a month</b>, with every update delivered automatically.</p>
        <figure class="mt-16 w-full">
          <picture>
            <source media="(min-width: 768px)" srcset="/assets/brand/seo-agent-hero.svg">
            <img src="/assets/brand/seo-agent-hero-static.png" width="1200" height="420" alt="SEO Agent audits a website, fixing noindex, 404 errors, toxic links and slow pages while the site climbs in Google" class="h-auto w-full rounded-2xl shadow-[0_8px_24px_rgba(0,0,0,0.08)] ring-1 ring-stone-900/10 dark:shadow-none dark:ring-white/10">
          </picture>
          <figcaption class="mt-3 text-center text-xs text-stone-600 dark:text-stone-400">Illustrative. Rankings depend on far more than an audit.</figcaption>
        </figure>
        <div class="mt-16 w-full">{proof_strip(note=False)}</div>
      </section>
      <div class="band band-sand">
      <section class="pin-fallback reveal pb-24" aria-label="Example audit run">
        <div class="terminal mx-auto max-w-3xl overflow-hidden rounded-2xl border border-stone-800 bg-stone-950 text-left shadow-[0_24px_48px_-24px_rgba(28,25,23,0.45)] dark:shadow-none">
          <div class="flex items-center gap-3 border-b border-stone-800 bg-stone-900 pr-2 pl-4">
            <span class="flex gap-1.5" aria-hidden="true"><span class="h-3 w-3 rounded-full bg-stone-700"></span><span class="h-3 w-3 rounded-full bg-stone-700"></span><span class="h-3 w-3 rounded-full bg-stone-700"></span></span>
            <span class="font-mono text-xs text-stone-400">claude · seo agent pro</span>
            <button type="button" class="terminal-replay group ml-auto inline-flex min-h-11 cursor-pointer items-center px-2"><span class="rounded-md border border-stone-700 px-2 py-0.5 font-mono text-[11px] text-stone-300 transition-colors group-hover:border-stone-500 group-hover:text-white">replay</span></button>
          </div>
          <div id="terminal-demo" class="terminal-body font-mono text-[12.5px] leading-6 text-stone-200 sm:text-sm" aria-live="off"></div>
        </div>
        <p class="mt-3 text-center text-xs text-stone-600 dark:text-stone-400">Illustrative run on a demo site. Real audits take longer and report the actual pages found.</p>
      </section>"""
    # ---- How it works: white panels on sand, each opening with a small piece
    # of the real product. The visuals are dark objects in both themes.
    MV = "flex h-32 flex-col justify-center gap-1 overflow-hidden rounded-md border border-white/10 bg-stone-950 px-4 font-mono text-xs leading-5 text-stone-300"
    ok = '<span class="text-[#4cc38a]">✓</span>'
    sev = lambda label, colour: f'<span class="w-[4.5rem] shrink-0 rounded px-1.5 text-center text-[11px] {colour}">{label}</span>'
    agent = lambda mark, name, note: f'<p class="grid grid-cols-[1rem_7.5rem_1fr]">{mark}<span>{name}</span><span class="text-stone-400">{note}</span></p>'
    cover_ring = f'<svg viewBox="0 0 100 100" class="h-8 w-8" aria-hidden="true"><circle cx="50" cy="50" r="40" fill="none" stroke="#e7e5e4" stroke-width="12"/><circle cx="50" cy="50" r="40" fill="none" stroke="#f59e0b" stroke-width="12" stroke-linecap="round" pathLength="100" stroke-dasharray="{AUDIT_SCORE} 100" transform="rotate(-90 50 50)"/></svg>'
    how_steps = [
        (
            "Install",
            f'Add SEO Agent to Claude Code in a few minutes. <a href="/install/" class="{LINK}">Install guide</a>.',
            f'<div class="{MV}"><p><span class="text-stone-400">$</span> cd ~/Downloads/seo-agent-pro</p><p><span class="text-stone-400">$</span> bash install.sh</p><p><span class="text-ember-500">&gt;</span> /seo setup</p></div>',
        ),
        (
            "Run an audit",
            f"Type {c('/seo audit https://client-site.com')}. Specialist agents crawl and check the site in parallel.",
            f'<div class="{MV}"><p class="mb-1"><span class="text-ember-500">&gt;</span> /seo audit client-site.com</p>'
            + agent(ok, "seo-technical", "9 findings")
            + agent(ok, "seo-content", "6 findings")
            + agent('<span class="text-ember-500">◌</span>', "seo-geo", "running")
            + "</div>",
        ),
        (
            "Review the findings",
            "Every issue comes with the affected URLs and the values found, ranked Critical to Low.",
            f'<div class="{MV} gap-2">'
            f'<p class="flex items-center gap-3">{sev("Critical", "bg-rose-500/15 text-rose-300")}<span class="min-w-0 truncate">robots.txt serves the homepage</span></p>'
            f'<p class="flex items-center gap-3">{sev("High", "bg-amber-500/15 text-amber-300")}<span class="min-w-0 truncate">One title shared by 9 pages</span></p>'
            f'<p class="flex items-center gap-3">{sev("Medium", "bg-blue-500/15 text-blue-300")}<span class="min-w-0 truncate">28 images with no width or height</span></p>'
            "</div>",
        ),
        (
            "Send the report",
            "Hand the client a PDF in your own branding, with a health score, action plan and roadmap.",
            f'<div class="{MV} flex-row items-center justify-start gap-4">'
            f'<div class="h-24 w-[4.25rem] shrink-0 overflow-hidden rounded-[4px] bg-white" aria-hidden="true">'
            f'<div class="flex h-9 flex-col gap-1 bg-[#14213d] px-1.5 pt-2"><i class="block h-1 w-6 rounded-full bg-white/40"></i><i class="block h-1.5 w-10 rounded-full bg-white/80"></i></div>'
            f'<div class="-mt-2 ml-1.5 w-fit rounded-full bg-white">{cover_ring}</div>'
            f'<div class="mt-1.5 flex gap-1 px-1.5"><i class="block h-2.5 flex-1 rounded-sm bg-stone-200"></i><i class="block h-2.5 flex-1 rounded-sm bg-rose-200"></i><i class="block h-2.5 flex-1 rounded-sm bg-stone-200"></i></div>'
            f"</div>"
            f'<div><p class="text-stone-400">PDF report</p><p class="mt-1 text-base text-white tabular-nums">{AUDIT_SCORE}<span class="text-xs text-stone-400"> / 100</span></p><p class="text-stone-400">15 issues · 2 critical</p></div>'
            "</div>",
        ),
    ]
    how_cards = "".join(
        f'''<li class="flex min-w-0 flex-col gap-6 rounded-2xl border border-stone-200 bg-white p-6 dark:border-stone-800 dark:bg-stone-900">
          {visual}
          <div class="flex items-start justify-between gap-6"><div><p class="font-mono text-xs text-ember-700 dark:text-ember-500">Step {n}</p><h3 class="mt-2 font-display text-2xl text-stone-950 dark:text-white">{e(t)}</h3><p class="mt-2 text-sm {P}">{d}</p></div>{numeral(n)}</div>
        </li>'''
        for n, (t, d, visual) in enumerate(how_steps, 1)
    )
    # Desktop with JS: one terminal stays pinned on the left while the four steps scroll past on the
    # right, and its screen changes with the step in view (main.js). .t-in lines fade in one by one.
    tin = lambda html, d, cls="": f'<p class="t-in {cls}" style="--d:{d}">{html}</p>'
    t_ok = '<span class="t-ok">✓</span>'
    t_sev = lambda label, colour: f'<span class="mr-3 inline-block w-[4.75rem] rounded px-1.5 text-center text-xs {colour}">{label}</span>'
    pane = "pin-pane terminal-body absolute inset-0 font-mono text-sm leading-6 text-stone-200"
    panes = [
        f'<div class="{pane}">'
        + tin('<span class="t-dim">$</span> cd ~/Downloads/seo-agent-pro', 0)
        + tin('<span class="t-dim">$</span> bash install.sh', 250)
        + tin(f"{t_ok} 8 commands installed", 700, "pl-[2ch]")
        + tin(f"{t_ok} Specialist agents ready", 950, "pl-[2ch]")
        + tin("&nbsp;", 1100)
        + tin('<span class="t-accent">&gt;</span> /seo setup', 1300)
        + tin(f'{t_ok} Ready. Try <span class="t-score">/seo audit &lt;url&gt;</span>', 1750, "pl-[2ch]")
        + "</div>",
        f'<div class="{pane} terminal-run"></div>',
        f'<div class="{pane}">'
        + tin('<span class="t-accent">&gt;</span> Findings, ranked Critical to Low', 0)
        + tin("&nbsp;", 100)
        + tin(f'{t_sev("Critical", "bg-rose-500/15 text-rose-300")} robots.txt serves the homepage', 250)
        + tin('<span class="t-dim">GET /robots.txt → 200 · text/html</span>', 400, "pl-[5.5rem]")
        + tin(f'{t_sev("Critical", "bg-rose-500/15 text-rose-300")} No canonical tags', 600)
        + tin('<span class="t-dim">0 of 40 pages</span>', 750, "pl-[5.5rem]")
        + tin(f'{t_sev("High", "bg-amber-500/15 text-amber-300")} One title shared by 9 pages', 950)
        + tin(f'{t_sev("High", "bg-amber-500/15 text-amber-300")} Mixed http and https signals', 1150)
        + tin(f'{t_sev("Medium", "bg-blue-500/15 text-blue-300")} 28 images with no width or height', 1350)
        + tin("&nbsp;", 1450)
        + tin('<span class="t-dim">… more in</span> ACTION-PLAN.md', 1600, "pl-[5.5rem]")
        + "</div>",
        f'<div class="{pane}">'
        + tin(f"{t_ok} PDF report written", 0)
        + tin('<span class="t-dim">in your own branding, ready to send</span>', 250, "pl-[2ch]")
        + f'<div class="t-in mt-6 flex items-center gap-6" style="--d:600">'
        f'<div class="h-44 w-32 shrink-0 overflow-hidden rounded-md bg-white shadow-[0_12px_30px_rgba(0,0,0,0.5)]">'
        f'<div class="flex h-16 flex-col gap-1.5 bg-[#14213d] px-3 pt-4"><i class="block h-1.5 w-10 rounded-full bg-white/40"></i><i class="block h-2 w-16 rounded-full bg-white/80"></i></div>'
        f'<div class="-mt-4 ml-3 w-fit rounded-full bg-white p-0.5"><svg viewBox="0 0 100 100" class="h-14 w-14"><circle cx="50" cy="50" r="40" fill="none" stroke="#e7e5e4" stroke-width="12"/><circle cx="50" cy="50" r="40" fill="none" stroke="#3fa877" stroke-width="12" stroke-linecap="round" pathLength="100" stroke-dasharray="72 100" transform="rotate(-90 50 50)"/></svg></div>'
        f'<div class="mt-3 flex gap-1.5 px-3"><i class="block h-4 flex-1 rounded-sm bg-stone-200"></i><i class="block h-4 flex-1 rounded-sm bg-rose-200"></i><i class="block h-4 flex-1 rounded-sm bg-stone-200"></i></div>'
        f'<div class="mt-2 flex flex-col gap-1 px-3"><i class="block h-1 rounded-full bg-stone-200"></i><i class="block h-1 w-4/5 rounded-full bg-stone-200"></i></div>'
        f"</div>"
        f'<div class="font-sans"><p class="text-xs text-stone-400">Health score</p><p class="text-4xl font-medium text-white tabular-nums">72<span class="text-base text-stone-400"> / 100</span></p><p class="mt-2 font-mono text-xs text-stone-300">Action plan · 4 phases</p></div>'
        f"</div></div>",
    ]
    pin_steps = "".join(
        f'<li class="relative flex min-h-[62vh] flex-col justify-center border-l border-stone-300 pl-10 dark:border-stone-700">{numeral(n, "text-7xl")}<p class="mt-5 font-mono text-xs text-ember-800 dark:text-ember-500">Step {n}</p><h3 class="mt-2 font-display text-4xl text-stone-950 dark:text-white">{e(t)}</h3><p class="mt-3 max-w-md text-lg {P}">{d}</p></li>'
        for n, (t, d, _) in enumerate(how_steps, 1)
    )
    pinned = f"""<div class="pin grid-cols-[1.15fr_1fr] gap-16">
          <div><div class="sticky top-24"><div class="terminal overflow-hidden rounded-2xl border border-stone-800 bg-stone-950 text-left shadow-[0_24px_48px_-24px_rgba(28,25,23,0.45)] dark:shadow-none">
            <div class="flex items-center gap-3 border-b border-stone-800 bg-stone-900 pr-2 pl-4">
              <span class="flex gap-1.5" aria-hidden="true"><span class="h-3 w-3 rounded-full bg-stone-700"></span><span class="h-3 w-3 rounded-full bg-stone-700"></span><span class="h-3 w-3 rounded-full bg-stone-700"></span></span>
              <span class="font-mono text-xs text-stone-400">claude · seo agent pro</span>
              <span class="pin-count ml-auto font-mono text-xs text-stone-400" aria-hidden="true">1 / 4</span>
              <button type="button" class="terminal-replay group inline-flex min-h-11 cursor-pointer items-center px-2"><span class="rounded-md border border-stone-700 px-2 py-0.5 font-mono text-[11px] text-stone-300 transition-colors group-hover:border-stone-500 group-hover:text-white">replay</span></button>
            </div>
            <div class="relative h-[25rem]" aria-hidden="true">{"".join(panes)}</div>
            <div class="h-0.5 bg-stone-800" aria-hidden="true"><i class="pin-bar block h-full w-1/4 bg-ember-500"></i></div>
          </div>
          <p class="mt-3 text-center text-xs text-stone-600 dark:text-stone-400">Illustrative run on a demo site.</p></div></div>
          <ol class="pin-steps">{pin_steps}</ol>
        </div>"""
    arrow_down = '<svg class="ml-2 h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 5v14"/><path d="m19 12-7 7-7-7"/></svg>'
    body += f'''
      <section class="reveal scroll-mt-10 pb-24" id="how-it-works">
        {intro("How it works", "From install to client report in four steps", center=True)}
        <ol class="pin-fallback grid grid-cols-1 gap-5 sm:grid-cols-2">{how_cards}</ol>
        {pinned}
        <div class="mt-10 flex justify-center"><a href="#pdf-preview" {BTN2}>Show me an example{arrow_down}</a></div>
      </section>
      </div>'''

    # ---- PDF preview ---------------------------------------------------------
    def pdf_head(title, n):
        return f'<div class="pdf-runner"><span class="pdf-brand"><i></i>{SAMPLE_AGENCY}</span><span>{title}</span><span>{n} / 4</span></div>'

    ring = lambda size, stroke: f'<svg viewBox="0 0 100 100" class="pdf-ring" style="width:{size}px;height:{size}px" aria-hidden="true"><defs></defs><circle cx="50" cy="50" r="42" fill="none" stroke="rgba(148,163,184,.25)" stroke-width="{stroke}"/><circle cx="50" cy="50" r="42" fill="none" stroke="#f59e0b" stroke-width="{stroke}" stroke-linecap="round" pathLength="100" class="pdf-arc" style="--score:{AUDIT_SCORE}"/></svg>'

    cover = f'''<div class="pdf-page" data-page="0">
          <div class="pdf-cover-band">
            <p class="pdf-kicker">SEO audit report</p>
            <p class="pdf-cover-title">{REDACT}</p>
            <p class="pdf-cover-sub">Full audit · 30 September 2026</p>
          </div>
          <div class="pdf-cover-body">
            <div class="pdf-cover-score">{ring(150, 10)}<div class="pdf-ring-label"><b class="pdf-count" data-target="{AUDIT_SCORE}">{AUDIT_SCORE}</b><span>Health score</span></div></div>
            <div class="pdf-cover-stats">
              <div><b class="pdf-count" data-target="15">15</b><span>issues found</span></div>
              <div><b class="pdf-count" data-target="2">2</b><span>critical</span></div>
              <div><b class="pdf-count" data-target="40">40</b><span>pages checked</span></div>
            </div>
            <p class="pdf-cover-verdict">Strong content foundations, held back by crawl and duplication problems. Fix the two critical issues first: both are quick wins.</p>
            <p class="pdf-label" style="margin-top:22px">Category scores</p>
            <div class="pdf-chips">{"".join(f'<span class="pdf-chip chip-{tone(v)}"><b>{v}</b>{n}</span>' for n, v in AUDIT_CATS)}</div>
          </div>
          <div class="pdf-foot"><span>Prepared by {SAMPLE_AGENCY}</span><span>Confidential</span></div>
        </div>'''

    cat_rows = "".join(
        f'<div class="pdf-cat"><span>{n}</span><span class="pdf-track"><i class="pdf-fill tone-{tone(v)}" style="--w:{v}%"></i></span><b>{v}</b></div>'
        for n, v in AUDIT_CATS
    )
    total = sum(n for _, n, _ in SEV)
    acc = 0
    stops = []
    colours = {"rose": "#f43f5e", "amber": "#f59e0b", "blue": "#3b82f6", "stone": "#a8a29e"}
    for _, n, col in SEV:
        start = acc / total * 100
        acc += n
        stops.append(f"{colours[col]} {start:.1f}% {acc / total * 100:.1f}%")
    legend = "".join(f'<li><i style="background:{colours[c]}"></i>{label}<b>{n}</b></li>' for label, n, c in SEV)
    summary = f'''<div class="pdf-page" data-page="1">
          {pdf_head("Executive summary", 2)}
          <p class="pdf-h">Executive summary</p>
          <p class="pdf-lead">The site is crawlable and content-rich, but duplicate signals and missing technical basics are capping its visibility.</p>
          <div class="pdf-two">
            <div class="pdf-panel"><p class="pdf-label">Scores by category</p>{cat_rows}</div>
            <div class="pdf-panel pdf-center"><p class="pdf-label">Issues by severity</p><div class="pdf-donut-wrap"><div class="pdf-donut" style="--donut:conic-gradient({', '.join(stops)})"></div><span class="pdf-donut-label"><b class="pdf-count" data-target="{total}">{total}</b>issues</span></div><ul class="pdf-legend">{legend}</ul></div>
          </div>
          <p class="pdf-label" style="margin-top:18px">Top priorities</p>
          <ol class="pdf-top">
            <li><em class="sev sev-critical">Critical</em>robots.txt returns the homepage, not crawl rules</li>
            <li><em class="sev sev-critical">Critical</em>No canonical tags on any page checked</li>
            <li><em class="sev sev-high">High</em>Internal links and redirects mix http and https</li>
          </ol>
          <div class="pdf-strip"><div><b>246</b>URLs in sitemap</div><div><b>40</b>pages checked</div><div><b>7</b>categories scored</div><div><b>0</b>pages with schema</div></div>
          <div class="pdf-foot"><span>{SAMPLE_AGENCY}</span><span>Page 2</span></div>
        </div>'''

    findings_data = [
        ("critical", "robots.txt serves the homepage", "GET /robots.txt → 200 · text/html", "Search engines receive a web page instead of crawl rules, so there is no pointer to the 246-URL sitemap.", "Serve a plain-text robots.txt that references /sitemap.xml."),
        ("critical", "No canonical tags", "0 of 40 pages · rel=\"canonical\" missing", "With www, non-www, http and https versions in play, Google has to guess which URL to rank.", "Add a self-referencing canonical to every template."),
        ("high", "Mixed http and https signals", "href=\"http://…/use-of-cookies\" · no HSTS header", "Links and first visits start on insecure URLs, wasting redirects and diluting signals.", "Point every internal link at https://www and enable HSTS."),
        ("high", "One title shared by 9 pages", "\"Gallery | Corporate Events…\" ×9", "Nine gallery pages compete for the same search, so none of them wins it.", "Write a unique title and description for each gallery."),
    ]
    finding_cards = "".join(
        f'''<div class="pdf-finding"><div class="pdf-finding-top"><em class="sev sev-{s}">{s.title()}</em><b>{t}</b></div><code>{e(ev)}</code><p><span>Impact</span>{imp}</p><p><span>Fix</span>{fix}</p></div>'''
        for s, t, ev, imp, fix in findings_data
    )
    findings = f'''<div class="pdf-page" data-page="2">
          {pdf_head("Findings", 3)}
          <p class="pdf-h">Findings with evidence</p>
          <p class="pdf-lead">Every issue shows what was found, where, and exactly what to change.</p>
          <div class="pdf-findings">{finding_cards}</div>
          <p class="pdf-label" style="margin-top:16px">Also found</p>
          <div class="pdf-more">
            <div><em class="sev sev-medium">Medium</em><span>28 homepage images with no width or height</span><code>CLS risk</code></div>
            <div><em class="sev sev-medium">Medium</em><span>Social share image URL is missing https://</span><code>og:image</code></div>
          </div>
          <div class="pdf-foot"><span>{SAMPLE_AGENCY}</span><span>Page 3</span></div>
        </div>'''

    phases = [
        ("Week 1", "Critical fixes", 18, ["Fix robots.txt", "Add canonical tags", "Force https://www"], "rose"),
        ("Weeks 2 to 3", "High impact", 38, ["Unique gallery titles", "LocalBusiness schema", "Defer 8 blocking scripts"], "amber"),
        ("Month 2", "Content and speed", 62, ["Compress 2.8 MB of images", "Expand 11 thin pages"], "blue"),
        ("Ongoing", "Monitor", 100, ["Re-audit monthly", "Track Core Web Vitals"], "emerald"),
    ]
    phase_rows = "".join(
        f'''<div class="pdf-phase"><div class="pdf-phase-when"><b>{w}</b><span>{name}</span></div><div class="pdf-phase-main"><span class="pdf-track pdf-track-lg"><i class="pdf-fill phase-{col}" style="--w:{pct}%"></i></span><ul>{"".join(f"<li>{it}</li>" for it in items)}</ul></div></div>'''
        for w, name, pct, items, col in phases
    )
    plan = f'''<div class="pdf-page" data-page="3">
          {pdf_head("Action plan", 4)}
          <p class="pdf-h">Action plan</p>
          <p class="pdf-lead">Fifteen fixes in four phases, ordered by impact and effort.</p>
          <div class="pdf-phases">{phase_rows}</div>
          <div class="pdf-callout"><b>Quick win.</b> The two critical fixes are small jobs, and they unblock most of this plan.</div>
          <div class="pdf-strip"><div><b>15</b>fixes in total</div><div><b>3</b>this week</div><div><b>4</b>phases</div><div><b>1</b>re-audit a month</div></div>
          <div class="pdf-foot"><span>{SAMPLE_AGENCY}</span><span>Page 4</span></div>
        </div>'''

    thumbs = "".join(
        f'<button type="button" class="pdf-tab{" is-active" if i == 0 else ""}" data-go="{i}"><span class="pdf-tab-n">0{i + 1}</span><span class="pdf-tab-t">{t}</span><span class="pdf-tab-d">{d}</span><i class="pdf-tab-bar"></i></button>'
        for i, (t, d) in enumerate([
            ("Cover", "Score, headline numbers and the verdict in one line."),
            ("Summary", "Category scores and severity at a glance."),
            ("Findings", "Evidence, impact and the fix for every issue."),
            ("Action plan", "Four phases, ready to quote from."),
        ])
    )
    # The report sits on a clay panel, like pages laid out on a desk.
    body += f'''
      <section class="reveal scroll-mt-10 pb-24" id="pdf-preview">
        <div class="rounded-[2rem] bg-clay px-5 py-12 sm:px-12 sm:py-16">
          <div class="grid items-center gap-12 lg:grid-cols-[1.1fr_1fr]">
            <div class="pdf-stage" role="img" aria-label="Preview of an SEO Agent Pro PDF report, white-labelled for a fictional agency. Four pages: cover with a health score of {AUDIT_SCORE} out of 100, executive summary, findings with evidence, and a four-phase action plan.">
              <div class="pdf-sheet pdf-sheet-back2" aria-hidden="true"></div>
              <div class="pdf-sheet pdf-sheet-back1" aria-hidden="true"></div>
              <div class="pdf-frame"><div class="pdf-scaler">{cover}{summary}{findings}{plan}</div></div>
            </div>
            <div>
              <p class="{EYEBROW}">The PDF report</p>
              <h2 class="mt-4 {H_SECTION}">Ready to send when the audit ends</h2>
              <p class="mt-5 text-lg {P}">Pro turns every audit into a colour-coded PDF in your own branding, with charts, evidence and a four-phase plan. Send it as it is, or walk the client through it page by page.</p>
              <div class="mt-8 flex flex-col gap-2">{thumbs}</div>
              <div class="mt-8 flex flex-wrap gap-3"><a href="/pricing/" {BTN}>Get Pro</a><a href="/commands/audit/" {BTN2}>See how audits work</a></div>
              <p class="mt-3 text-xs text-stone-600 dark:text-stone-400">Colour PDF reports are included in SEO Agent Pro.</p>
            </div>
          </div>
        </div>
      </section>'''

    # ---- Lite or Pro: picture left (one finding, two ways), argument right, then a ruled spec sheet.
    why_pro = "".join(
        f'<div class="grid gap-x-8 gap-y-1 border-b border-dashed border-stone-300 py-5 md:grid-cols-[3rem_1fr_1.6fr] md:items-baseline dark:border-stone-700"><span class="font-mono text-xs text-ember-700 dark:text-ember-500" aria-hidden="true">{n:02d}</span><dt class="font-display text-2xl text-stone-950 dark:text-white">{t}</dt><dd class="{P}">{d}</dd></div>'
        for n, (t, d) in enumerate([
            ("Evidence on every finding", "Each issue names the affected URLs and the value found on the page. Anything that would apply to any site is cut before the report is written."),
            ("A report you can send", "A clean A4 PDF with the health score, charts and an action plan in four phases."),
            ("Your brand on every report", "Set your logo, colours and tone of voice once and every export follows them. White-label reports are included in Pro."),
            ("Licensed for client work", "Your Pro licence covers audits and reports you deliver to clients. The reports are yours."),
            ("Eight commands, not a long menu", "Audit, content, local, AI search, backlinks, strategy and Google data, so there is less to learn before you get a result."),
        ], 1)
    )
    body += f'''
      <section class="reveal scroll-mt-10 pb-24" id="why-pro">
        <div class="grid items-center gap-12 lg:grid-cols-2">
          <div>
            <p class="{EYEBROW}">Lite or Pro</p>
            <h2 class="mt-4 font-display text-4xl leading-[1.1] font-normal tracking-[-0.01em] text-balance text-stone-950 dark:text-white">Free tools find the problems. Pro puts them in front of the client</h2>
            <p class="mt-5 text-lg {P}">Free Claude Code SEO agents are a good way to learn what is possible, and Lite is free for the same reason. Pro is for people who hand audits to clients or a boss, where the output has to read well without a clean-up session first.</p>
            <p class="mt-6 {P}">Try Lite first. If 10 pages covers what you do, you may not need Pro.</p>
            <div class="mt-6 flex flex-wrap gap-3"><a href="/download/" {BTN}>Try Lite free</a><a href="/pricing/" {BTN2}>See Pro pricing</a></div>
          </div>
          {compare_slider()}
        </div>
        <dl class="mt-16 border-t-2 border-stone-900 dark:border-stone-200">{why_pro}</dl>
      </section>'''

    # ---- Proof, then the tools it works with, on a white band.
    features = "".join(
        f'<li class="flex gap-5">{numeral(i, "w-12 shrink-0 text-4xl")}<div><h3 class="font-display text-xl text-stone-950 dark:text-white">{t}</h3><p class="mt-1 text-sm {P}">{d}</p></div></li>'
        for i, (t, d) in enumerate([
            ("A score anyone gets", "One number out of 100, weighted across seven categories. Clients understand it in seconds."),
            ("Evidence on every issue", "The URL, the value found and why it costs rankings."),
            ("A plan, not a pile of problems", "Fixes ranked Critical to Low and grouped into four phases, so everyone knows what happens first."),
            ("A PDF in your branding", "Colour-coded, charted and ready to present the moment the audit finishes."),
        ], 1)
    )
    body += f'''{findings_ticker()}
      <div class="band band-white">
      <section class="reveal scroll-mt-10 pb-24">
        {intro("What you and your clients receive", "Proof, not opinions", lead="Every finding arrives with the URL, the evidence and the fix. Below is a real test audit of a UK events company, with its name hidden.")}
        <div class="grid items-center gap-12 md:grid-cols-2">
          {sample_audit_card()}
          <ul class="flex flex-col gap-7">{features}</ul>
        </div>
      </section>
      <section class="reveal scroll-mt-10 pb-24" id="integrations">
        {integration_hub()}
      </section>
      </div>'''

    body += f'''
      <section class="dot-field reveal scroll-mt-10 pb-24" id="commands">
        {intro("Commands", "Eight commands, one for each job")}
        {bento_commands()}
        <p class="mt-1 text-sm"><a href="/commands/" class="inline-block py-3 {LINK}">See every command in detail</a></p>
      </section>'''

    body += f'''
      <div class="band band-sand">
      <section class="reveal scroll-mt-10 pb-24" id="white-label">
        <div class="grid gap-x-12 gap-y-6 md:grid-cols-2 md:items-end">
          <div>
            <p class="{EYEBROW}">White-label reports</p>
            <h2 class="mt-4 {H_SECTION}">Your brand on every report</h2>
            <p class="mt-5 text-lg {P}">Add your logo, colours and tone of voice once. Every audit PDF follows them from then on, with no SEO Agent branding on it.</p>
          </div>
          {ul([
            "Logo, colours and fonts across the whole report",
            "A tone of voice that matches how your agency writes",
            "A separate profile for each client or brand, if you work for several",
            "A clean default design if you do not set one",
          ])}
        </div>
        <div class="mt-12">{brand_gallery()}</div>
        <div class="mt-8"><a href="/white-label/" {BTN2}>See white-label reports</a></div>
      </section>
      </div>'''

    body += f'''
      <section class="reveal scroll-mt-10 pb-24" id="pricing">
        {intro("Pricing", f"Free to try. {PRO_MONTHLY} a month for Pro", title_html=f"Free to try. {monthly()} a month for Pro", lead="VAT included. Cancel any time. Try Lite on a small site first and upgrade when you need full audits and client reports.", center=True)}
        {pricing_cards(receipt=True)}
      </section>'''

    # ---- About: a stamp-style seal next to the story.
    body += f'''
      <div class="band band-white">
      <section class="reveal scroll-mt-10 pb-24">
        <div class="grid items-center gap-10 md:grid-cols-[auto_1fr] md:gap-16">
          <div class="relative mx-auto flex h-44 w-44 flex-col items-center justify-center rounded-full border border-stone-300 bg-paper text-center dark:border-stone-700">
            <span class="absolute inset-2 rounded-full border border-dashed border-ember-500/50" aria-hidden="true"></span>
            <span class="font-display text-6xl leading-none text-stone-950 dark:text-white">12+</span>
            <span class="mt-2 font-mono text-xs text-stone-600 dark:text-stone-400">years in SEO</span>
          </div>
          <div>
            <p class="{EYEBROW}">Built by an SEO, for anyone to use</p>
            <h2 class="mt-4 font-display text-4xl leading-[1.1] font-normal tracking-[-0.01em] text-balance text-stone-950 dark:text-white">Twelve years of SEO, built into every command</h2>
            <p class="mt-5 {P}">SEO Agent is built by Dan Lowry, an SEO with more than 12 years in the industry. That experience is built into every command, so you do not need to be an SEO expert or know the technical side to use it. Run a command and you get a professional audit, with the expertise done for you. Pro subscribers also get direct access to Dan. <a href="https://linkedin.com/in/dan-lowry-seo" target="_blank" rel="noopener noreferrer" class="{LINK}">Connect on LinkedIn</a>.</p>
          </div>
        </div>
      </section>
      </div>
      <div class="band band-dark">{cta(bare=True)}
      </div>'''
    return page(
        "/",
        "SEO Agent: client-ready SEO audits for Claude Code",
        f"SEO Agent turns Claude Code into an SEO department: 8 commands, parallel specialist agents, a health score, a prioritised action plan and client-ready PDF reports. Free Lite, or Pro from £9.99 a month.",
        "/",
        [],
        body,
        extra_ld=SOFTWARE_LD,
    )

INTEGRATIONS = [
    {
        "name": "Screaming Frog", "logo": "screaming-frog", "badge": "Built in", "kind": "Crawling",
        "short": "SEO Agent runs the crawl on your own machine, then reads a compact summary of the results instead of fetching every page.",
        "points": [
            "One command starts a headless crawl and exports the data.",
            "Counts and example URLs for titles, descriptions, headings, thin content, slow pages, orphan pages and indexability.",
            "Cuts the amount Claude has to read on larger sites, so audits finish faster and use less context.",
        ],
        "needs": "Your own Screaming Frog installation and licence.",
    },
    {
        "name": "Ahrefs", "logo": "ahrefs", "badge": "Official MCP", "kind": "Backlinks and keywords",
        "short": "Connect Ahrefs through its official MCP server and bring link and keyword data straight into backlink and strategy work.",
        "points": [
            "Referring domains, anchors and competitor link gaps.",
            "Keyword and ranking data for content and strategy plans.",
            "Uses your Ahrefs plan's monthly API units.",
        ],
        "needs": "An Ahrefs plan with API access (Lite and above).",
    },
    {
        "name": "Semrush", "logo": "semrush", "badge": "Official MCP", "kind": "Backlinks and keywords",
        "short": "Connect Semrush through its remote MCP server for domain, keyword and backlink data alongside your audit.",
        "points": [
            "Domain analytics and competitor research.",
            "Keyword research and backlink data.",
            "Uses the API units on your Semrush plan.",
        ],
        "needs": "A Semrush plan that includes API units.",
    },
    {
        "name": "Sitebulb", "logo": "sitebulb", "badge": "MCP or export", "kind": "Crawling",
        "short": "Bring Sitebulb audit data into SEO Agent through Sitebulb's MCP connection or an export, and turn it into a client-ready report.",
        "points": [
            "Analyse your Sitebulb exports with the same scoring and action plans.",
            "Useful when you already crawl in Sitebulb and want the report written for you.",
        ],
        "needs": "Your own Sitebulb licence.",
    },
]
BADGE = "rounded-md border border-stone-200 px-2 py-0.5 font-mono text-xs text-stone-600 dark:border-stone-800 dark:text-stone-400"


def integration_logo(x):
    """The tool's logo on a white tile, so it reads in both themes. Skipped until the file is in place."""
    for ext in ("svg", "png"):
        if os.path.exists(os.path.join(SRC, "public", "assets", "integrations", f"{x['logo']}.{ext}")):
            return f'<span class="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-white ring-1 ring-stone-900/10 dark:ring-white/10"><img src="/assets/integrations/{x["logo"]}.{ext}" alt="" width="24" height="24" class="h-6 w-6 object-contain"></span>'
    return ""


def integration_cards(detail=False):
    out = []
    for x in INTEGRATIONS:
        pts = ul(x["points"]) if detail else ""
        needs = f'<p class="mt-4 text-xs text-stone-600 dark:text-stone-400">Needs: {e(x["needs"])}</p>' if detail else ""
        out.append(
            f'<div class="{CARD}"><div class="flex flex-wrap items-center justify-between gap-2"><div class="flex items-center gap-3">{integration_logo(x)}<h3 class="text-lg font-medium text-stone-900 dark:text-white">{e(x["name"])}</h3></div><span class="{BADGE}">{e(x["badge"])}</span></div>'
            f'<p class="mt-1 font-mono text-xs text-stone-600 dark:text-stone-400">{e(x["kind"])}</p><p class="mt-3 text-sm {P}">{e(x["short"])}</p>{pts}{needs}</div>'
        )
    return f'<div class="grid gap-4 sm:grid-cols-2">{"".join(out)}</div>'


def integrations_page():
    body = hero(
        "Integrations",
        "Works with the SEO tools you already pay for",
        "Plug your crawler and your data tools into SEO Agent Pro. Crawl faster, use less of Claude's context and fill your client reports with the data you trust.",
        tier_tag({"lite": False}),
    )
    body += section("Supported tools", integration_cards(detail=True))
    body += section(
        "Why connect a crawler",
        ul(
            [
                "<strong>Faster audits.</strong> A desktop crawler is built to fetch thousands of URLs. SEO Agent reads its results instead of fetching every page itself.",
                "<strong>Lower token use.</strong> Claude reads counts and examples, not raw HTML, so large sites fit comfortably.",
                "<strong>Data you trust.</strong> Findings are based on the same crawl data your team already uses and understands.",
            ]
        ),
    )
    body += section(
        "How it works",
        steps(
            [
                ("Install the tool", "Use your existing Screaming Frog, Ahrefs, Semrush or Sitebulb account. SEO Agent does not resell or bundle them."),
                ("Run an audit", f"Type {c('/seo audit https://client-site.com')}. If a supported crawler is installed, SEO Agent offers to use it."),
                ("Get the report", "Findings, scores and the action plan are built from the connected data and delivered as a client-ready PDF."),
                ("Keep control", "Everything runs on your computer with your own accounts and licences."),
            ]
        ),
    )
    body += section(
        "Questions",
        faq_list(
            [
                ("Do I need these tools to use SEO Agent?", "No. SEO Agent crawls and audits on its own. Integrations are optional and available in Pro."),
                ("Are the tools included in the price?", "No. You use your own accounts and licences, so you stay in control of those costs."),
                ("Can you add another tool?", f'Probably. Email <a href="mailto:{SUPPORT_EMAIL}" class="{LINK}">{SUPPORT_EMAIL}</a> with the tool you use and what you would want from it.'),
            ]
        ),
    )
    body += '<p class="pb-10 text-xs text-stone-600 dark:text-stone-400">Screaming Frog, Ahrefs, Semrush and Sitebulb are trademarks of their respective owners. SEO Agent is an independent product and is not affiliated with or endorsed by them.</p>'
    body += cta()
    return page(
        "/integrations/",
        "Integrations: Screaming Frog, Ahrefs, Semrush and Sitebulb | SEO Agent",
        "Connect Screaming Frog, Ahrefs, Semrush and Sitebulb to SEO Agent Pro to crawl faster, use less context and build client-ready reports from the data you trust.",
        "/integrations/",
        [("/", "Home"), ("/integrations/", "Integrations")],
        body,
    )



# ---------------------------------------------------------------- white-label
def buttons(*links):
    out = "".join(f'<a href="{href}" {BTN if i == 0 else BTN2}>{label}</a>' for i, (label, href) in enumerate(links))
    return f'<div class="flex flex-wrap gap-3 pb-16">{out}</div>'


def white_label_page():
    body = hero(
        "White-label",
        "Audit reports that look like they came from your agency",
        "Tell SEO Agent your logo, colours and tone of voice once. Every audit report and PDF you export after that follows them, so what reaches the client looks and sounds like you.",
        tier_tag({"lite": False}),
    )
    body += section("One audit, six brands", brand_gallery())
    body += section(
        "How it works",
        steps(
            [
                ("Run /seo brand", "Answer a few questions in Claude Code: your agency name, logo, website and contact details."),
                ("Choose your colours and font", "Enter your main and accent colours as hex codes, or describe them and SEO Agent suggests some. Pick serif, sans serif or any font installed on your computer."),
                ("Describe your tone of voice", "A few lines on how your reports should sound, whether you write in British or American English, and any phrases to use or avoid."),
                ("Run audits as normal", "Every PDF report uses your brand from then on, and SEO Agent can rebuild your last report in the new brand straight away."),
            ]
        )
        + f'<p class="mt-5 {P}">You do this once, in {c("/seo setup")}, and can change it whenever you like.</p>',
    )
    body += section(
        "What follows your brand",
        ul(
            [
                'The cover page, logo and "prepared by" line',
                "Colours across headings, charts and highlights",
                "Fonts",
                "The footer and contact details",
                "The tone of the summary and recommendations",
            ]
        ),
    )
    body += section(
        "What stays exactly the same",
        f'<p class="max-w-2xl {P}">The findings, the evidence and the scores. Every issue still shows the URLs and values found, so the report stays accurate whatever it looks like.</p>',
    )
    body += section(
        "No brand set yet?",
        f'<p class="max-w-2xl {P}">Out of the box, reports use a clean, neutral design with no business name or credit line, so they are ready to send from the first audit.</p>',
    )
    body += section(
        "Built for agencies",
        ul(
            [
                "Your own logo and colours, with no SEO Agent branding on the cover",
                "No SEO Agent credit line on your reports",
                "Separate brand profiles for separate clients or brands, one folder each",
                "Licensed for client work, on up to three of your computers",
                f"{sub_both()}, {sale_vat()}, with no seat fees",
            ]
        ),
    )
    body += buttons(("Get Pro", "/pricing/"), ("Try Lite free", "/download/"))
    body += section(
        "White-label questions",
        faq_list(
            [
                ("Is white-labelling included in Pro?", f"Yes. It is included in the Pro subscription. Lite writes a plain Markdown summary and does not include it."),
                ("Do Pro reports show the SEO Agent name?", "No. Pro reports carry no SEO Agent credit line. Once you set your brand, the reports carry only your branding."),
                ("Where is my brand information stored?", "On your own computer. SEO Agent does not upload your logo or settings."),
                ("Do I need design skills?", "No. You need your logo file and your brand colours as hex codes. Everything else has a sensible default."),
                ("Will it change what the audit finds?", "No. Your brand changes how the report looks and sounds. The findings, evidence and scores are the same."),
                ("Can I use more than one brand?", "Yes. Keep a brand profile in each client or brand folder and open Claude Code in that folder before you run an audit. SEO Agent uses the profile it finds there, and falls back to your default profile if the folder has none. You set up the folders yourself, and SEO Agent shows which profile it is using before each export."),
                ("Can I change my brand later?", "Yes. Update it in settings and every report from then on uses the new version. Reports you have already exported are not changed."),
            ]
        ),
    )
    body += cta()
    return page(
        "/white-label/",
        "White-label SEO audit reports for Claude Code | SEO Agent",
        "Set your logo, colours and tone of voice once and every SEO Agent report follows your brand. White-label audit PDFs for agencies, in Pro.",
        "/white-label/",
        [("/", "Home"), ("/white-label/", "White-label")],
        body,
    )


# ---------------------------------------------------------------- comparisons
def compare_agents_page():
    body = hero(
        "Compare",
        "SEO Agent or another Claude SEO agent?",
        "Several SEO agents now run inside Claude Code, and some are free and very good. This page explains where SEO Agent fits so you can choose the right one.",
    )
    body += f"""
      <div class="grid gap-6 pb-16 md:grid-cols-2">
        <div class="{CARD}"><h2 class="mb-4 font-semibold text-stone-900 dark:text-white">Another agent is probably right if</h2>{ul([
            "You want the widest range of commands and are happy to tidy the output yourself",
            "You want to read and change the code",
            "You only audit your own sites",
        ])}</div>
        <div class="{CARD}"><h2 class="mb-4 font-semibold text-stone-900 dark:text-white">SEO Agent is probably right if</h2>{ul([
            "You deliver audits to clients or a boss and need a report that reads well straight away",
            "You want reports to carry your own logo, colours and tone of voice without any manual design work",
            "You want the URLs and values found behind every finding",
            "You would rather learn eight commands than a long menu",
            f"You are happy to pay {sub_price()}",
        ])}</div>
      </div>"""
    body += section(
        "Using more than one is fine",
        f'<p class="max-w-2xl {P}">Lite is free, so run it next to whatever you use now and compare the output on the same site.</p>'
        f'<p class="mt-4 max-w-2xl text-sm text-stone-600 dark:text-stone-400">We have not named other agents here. Features change quickly, so check each agent\'s own page for what it includes today.</p>',
    )
    body += cta()
    return page(
        "/compare/other-claude-seo-agents/",
        "SEO Agent or another Claude SEO agent? | SEO Agent",
        "Several SEO agents now run inside Claude Code, and some are free and very good. This page explains where SEO Agent fits so you can choose the right one.",
        "/compare/other-claude-seo-agents/",
        [("/", "Home"), ("/compare/other-claude-seo-agents/", "SEO Agent or another Claude SEO agent?")],
        body,
    )


def compare_tools_page():
    body = hero(
        "Compare",
        "SEO Agent and the tools you already use",
        "SEO Agent is not trying to replace your crawler or your SEO platform. Crawlers and platforms hold detailed crawl data and large keyword and link databases. SEO Agent turns audit findings into a scored report and an action plan.",
    )
    body += section(
        "Where each fits",
        ul(
            [
                "Use your crawler when you need to explore crawl data in detail, filter it and export it.",
                "Use your SEO platform when you need keyword and link databases.",
                "Use SEO Agent when you need the findings explained, ranked and written up for someone else, in your own branding.",
                "Use all three when you want the detail of a crawl, the data behind it and a report at the end.",
            ]
        )
        + f'<p class="mt-6 max-w-2xl {P}">SEO Agent works with Screaming Frog, Ahrefs, Semrush and Sitebulb data, so the report sits on top of what you already pay for. The comparison is not like for like, which is the point: if you would otherwise write the report by hand, that is the step it removes.</p>'
        + f'<p class="mt-4 text-sm"><a href="/integrations/" class="{LINK} inline-block py-3.5">See how the integrations work</a></p>',
    )
    body += '<p class="pb-10 text-xs text-stone-600 dark:text-stone-400">Screaming Frog, Ahrefs, Semrush and Sitebulb are trademarks of their respective owners. SEO Agent is an independent product and is not affiliated with or endorsed by them.</p>'
    body += cta()
    return page(
        "/compare/your-existing-seo-tools/",
        "SEO Agent and the tools you already use | SEO Agent",
        "SEO Agent is not trying to replace your crawler or your SEO platform. It turns audit findings into a scored report and an action plan, on top of the tools you already pay for.",
        "/compare/your-existing-seo-tools/",
        [("/", "Home"), ("/compare/your-existing-seo-tools/", "SEO Agent and the tools you already use")],
        body,
    )


# ---------------------------------------------------------------- ad landing pages
# Reached only from ads: noindex, follow; kept out of the sitemap, navigation, footer and internal links.
AD_ROBOTS = "noindex, follow"


def reddit_page():
    body = hero(
        None,
        "Free SEO audits in Claude Code. Pay only if you need client reports.",
        "You found this page from Reddit, so here is the short version.",
    )
    body += f'<div class="flex max-w-2xl flex-col gap-5 pb-10 {P}">' + "".join(
        f'<p><strong class="text-stone-900 dark:text-white">{t}</strong> {d}</p>'
        for t, d in [
            ("What it is.", "SEO Agent adds eight SEO commands to Claude Code. They crawl a site, check the technical and on-page basics, and write up what they find with a health score and a prioritised plan."),
            ("What is free.", f"Lite is MIT licensed and runs Snapshot audits of up to 10 pages, plus single-page analysis with {c('/seo analyse')}. Download it, try it on a site you know well and see whether the findings are right."),
            ("What Pro adds.", f"All eight commands, audits of up to 500 pages, complete findings with evidence, PDF reports in your own branding and every update. It costs {sub_both()}, {sale_vat()}, and installs on up to three of your computers."),
            ("What it does not do.", "It does not replace the keyword and link databases in the big SEO platforms, though it can connect to them. The health score is a way to prioritise work, not a Google metric. It reads the public site and writes files on your computer, and it never changes your website."),
            ("What you need.", "Claude Code with your own Anthropic account, Python 3.10 or later and Git for Lite."),
        ]
    ) + "</div>"
    body += buttons(("Download Lite", "/download/"), (get_pro_label("See Pro pricing"), "/pricing/"))
    body += f'<p class="pb-20 {P}">Feedback is welcome. Email <a href="mailto:{SUPPORT_EMAIL}" class="{LINK}">{SUPPORT_EMAIL}</a> with anything Lite gets wrong.</p>'
    return page(
        "/reddit/",
        "Free SEO audits in Claude Code | SEO Agent",
        f"SEO Agent adds eight SEO commands to Claude Code. Lite is free and MIT licensed. Pro adds full audits and PDF reports in your own branding from {PRO_MONTHLY} a month.",
        "/reddit/",
        [],
        body,
        noindex=AD_ROBOTS,
    )


def agencies_page():
    body = hero(
        None,
        "SEO audits that carry your brand, run from your terminal",
        "Raw audit output usually needs rewriting and re-formatting before a client sees it. SEO Agent produces a health score, evidence for every finding and a PDF report in your own branding, so more of your time goes on the fixes and less on formatting.",
    )
    body += section(
        "For freelancers and small agencies",
        ul(
            [
                "Run an audit with one command and review findings ranked from Critical to Low",
                "Add your logo, colours and tone of voice once, and every report follows them",
                "Send a PDF with an action plan in four phases",
                "Use it on client work under your Pro licence, on up to three of your computers",
                f"Pay {sub_both()}, {sale_vat()}, with no seat fees",
            ]
        ),
    )
    body += section(
        "For teams that already use Screaming Frog, Ahrefs, Semrush or Sitebulb",
        f'<p class="max-w-2xl {P}">SEO Agent works with their data, so the audit report sits on top of the tools you already pay for.</p>',
    )
    body += buttons((get_pro_label("Get Pro"), "/pricing/"), ("Try Lite free", "/download/"))
    body += f'<p class="pb-20 {P}">Would rather not run it yourself? <a href="/audit-request/" class="{LINK}">Request an audit</a> and we will run it for you.</p>'
    return page(
        "/agencies/",
        "SEO audits that carry your brand | SEO Agent",
        f"SEO Agent produces a health score, evidence for every finding and a PDF report in your own branding. For freelancers and small agencies, from {PRO_MONTHLY} a month.",
        "/agencies/",
        [],
        body,
        noindex=AD_ROBOTS,
    )


def seo_audit_tool_page():
    body = hero(
        None,
        "Technical SEO audit software that runs in Claude Code",
        f"SEO Agent crawls a site, checks technical, content and AI search issues, and returns a health score with a prioritised action plan. Lite is free. Pro adds full audits of up to 500 pages and white-label PDF reports from {sub_price()}.",
    )
    body += section(
        "How it works",
        '<ol class="grid gap-4 sm:grid-cols-2">'
        + "".join(
            f'<li class="{CARD} flex items-center gap-4"><span class="flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-stone-900 text-xs font-semibold text-white dark:bg-white dark:text-stone-900">{n}</span><span class="text-stone-900 dark:text-white">{t}</span></li>'
            for n, t in enumerate(
                [
                    "Install SEO Agent in Claude Code",
                    f"Run {c('/seo audit https://your-site.com')}",
                    "Review findings with the URLs and values found",
                    "Send the PDF report in your own branding",
                ],
                1,
            )
        )
        + "</ol>",
    )
    body += section("Sample audit", f'<div class="max-w-xl">{sample_audit_card()}</div>')
    body += section("Plans", pricing_cards(sale_cta=True))
    body += f'<section class="pb-20">{proof_strip(centered=False)}</section>'
    return page(
        "/seo-audit-tool/",
        "Technical SEO audit software for Claude Code | SEO Agent",
        f"SEO Agent crawls a site, checks technical, content and AI search issues, and returns a health score with a prioritised action plan. Lite is free. Pro is from {PRO_MONTHLY} a month.",
        "/seo-audit-tool/",
        [],
        body,
        noindex=AD_ROBOTS,
    )


# ---------------------------------------------------------------- 404
def not_found_page():
    # Served by Apache for any missing URL (see .htaccess below), so it keeps the normal nav and footer.
    body = hero(
        "404",
        "Page not found",
        "The page you were looking for does not exist or has moved. Try one of these instead.",
    )
    body += f"""
      <div class="grid gap-4 pb-20 sm:grid-cols-2">{"".join(
          f'<a href="{href}" class="{CARD} block transition hover:border-stone-400 dark:hover:border-stone-600"><h2 class="font-semibold text-stone-900 dark:text-white">{t}</h2><p class="mt-1 text-sm {P}">{d}</p></a>'
          for href, t, d in [
              ("/", "Home", "What SEO Agent does and a sample audit."),
              ("/commands/", "Commands", "All eight commands in detail."),
              ("/pricing/", "Pricing", "Free Lite, or Pro from £9.99 a month."),
              ("/faq/", "FAQ", "Answers to the questions people ask most."),
          ]
      )}</div>"""
    page("/404/", "Page not found | SEO Agent", "The page you were looking for does not exist or has moved.", "/404/", [], body, noindex=True, canonical=False)


SCORING_FAQ = [
    ("What is GEO?", "GEO stands for generative engine optimisation. It is the practice of making content easy for AI tools such as Google AI Overviews, ChatGPT search and Perplexity to find, understand and quote."),
    ("Is the GEO score the same as the health score?", "No. The health score covers the whole of SEO, with AI search readiness as one category. The GEO score looks only at how likely each page is to be quoted in AI answers. Strong SEO still helps, because many AI tools draw on search results."),
    ("Which commands produce the scores?", f'Every {c("/seo audit")} gives a health score. {c("/seo geo")} gives the GEO score, and {c("/seo geo --site")} scores every key page and ranks them by what to fix first.'),
    ("Can I put the scores in client reports?", f'Yes. SEO Agent Pro adds both scores to <a href="/white-label/" class="{LINK}">white-label PDF reports</a> with your logo, colours and tone of voice.'),
    ("Does a high GEO score guarantee AI citations?", "No. Nobody can guarantee that an AI tool will quote a page, and results vary by platform and industry. The score shows how well a page follows the patterns that published research links to citations, so you know what to fix first."),
]


def scoring_page():
    body = hero(
        "Scoring",
        "How SEO Agent scores your website",
        "Every audit ends with a website health score, and the geo command adds a GEO score for AI search. Both are out of 100, both are built from published research, and both show you what to fix first.",
    )
    body += section(
        "Why AI citations matter now",
        f"""<div class="flex max-w-3xl flex-col gap-4 {P}">
          <p>Fewer people click through to websites when an AI answer appears. <a href="https://www.pewresearch.org/short-reads/2025/07/22/google-users-are-less-likely-to-click-on-links-when-an-ai-summary-appears/" target="_blank" rel="noopener noreferrer" class="{LINK}">Pew Research Center</a> found Google users were less likely to click a link when an AI summary was shown, and <a href="https://ahrefs.com/blog/ai-overviews-reduce-clicks-update/" target="_blank" rel="noopener noreferrer" class="{LINK}">Ahrefs</a> found AI Overviews reduced clicks by 58%.</p>
          <p>When AI tools answer your customers' questions, the businesses they quote get the visibility. The GEO score shows how ready each page is to be one of them.</p>
        </div>""",
    )
    body += section(
        "The website health score",
        f'<p class="mb-5 max-w-3xl {P}">The health score combines the main areas of a full SEO audit. Each category is scored, weighted and combined into one number, with the top priorities listed underneath.</p>'
        + table(
            [
                ["Content quality", "23%"],
                ["Technical SEO", "22%"],
                ["On-page SEO", "20%"],
                ["Schema and structured data", "10%"],
                ["Performance (Core Web Vitals)", "10%"],
                ["AI search readiness", "10%"],
                ["Images", "5%"],
            ],
            head=["Category", "Weight"],
            mono_first=False,
        ),
    )
    body += section(
        "The GEO score",
        f'<p class="mb-5 max-w-3xl {P}">The GEO score rates each page out of 100 across four groups. It combines an AI review of the page (60%) with rule-based checks of its server HTML (40%), the version AI crawlers actually read.</p>'
        + table(
            [
                ["Answerability", "The page answers the questions it should win, near the top, with headings written as questions and the obvious follow-ups covered", "40"],
                ["Extractability", "Passages make sense on their own, at a length AI tools can quote, with clear headings, lists and tables", "36"],
                ["Evidence", "Statistics, named sources, first-hand detail and structured data", "20"],
                ["Freshness", "Visible dates and named authors", "4"],
            ],
            head=["Group", "What we check", "Points"],
            mono_first=False,
        )
        + f'<p class="mt-5 max-w-3xl text-sm {P}">Alongside the page scores, the GEO report checks the site as a whole: whether AI crawlers are allowed in, whether pages work without JavaScript, how often the brand is mentioned elsewhere, and whether an llms.txt file exists. Google has said llms.txt is not needed, so its absence is reported but not scored.</p>',
    )
    body += section(
        "The research behind the GEO score",
        f"""<div class="grid gap-4 sm:grid-cols-3">
          <div class="{CARD}"><h3 class="font-semibold text-stone-900 dark:text-white">Answer the question early</h3><p class="mt-2 text-sm {P}"><a href="https://signal.zyppy.com/ai-citation-ranking-factors/" target="_blank" rel="noopener noreferrer" class="{LINK}">Zyppy's AI Citation Ranking Factors analysis</a> rated query-answer match 9.2 out of 10 and having the answer near the top of the page 8.8 out of 10, two of its strongest factors.</p></div>
          <div class="{CARD}"><h3 class="font-semibold text-stone-900 dark:text-white">Back up your claims</h3><p class="mt-2 text-sm {P}">The <a href="https://arxiv.org/abs/2311.09735" target="_blank" rel="noopener noreferrer" class="{LINK}">GEO paper</a> from Princeton and partners, published at KDD 2024, found adding statistics improved visibility in AI answers by up to around 40% in its experiments. Citing sources and adding quotations also helped.</p></div>
          <div class="{CARD}"><h3 class="font-semibold text-stone-900 dark:text-white">Keep it current</h3><p class="mt-2 text-sm {P}"><a href="https://ahrefs.com/blog/do-ai-assistants-prefer-to-cite-fresh-content/" target="_blank" rel="noopener noreferrer" class="{LINK}">Ahrefs analysed around 17 million URLs</a> cited by AI assistants and found they were 25.7% fresher on average than pages in standard Google results.</p></div>
        </div>
        <p class="mt-5 max-w-3xl text-sm {P}">The four groups follow a GEO scoring framework built on these three studies. We update the scoring as new research is published.</p>""",
    )
    body += section(
        "What the scores are not",
        f'<p class="max-w-3xl {P}">The scores show how well a site and its pages follow the patterns that research links to rankings and AI citations. They are estimates to help you decide what to fix first, not a measure of current AI visibility or a promise of results.</p>',
    )
    body += section("Frequently asked questions", faq_list(SCORING_FAQ))
    body += cta()
    faq_ld = {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": re.sub(r"<[^>]+>", "", a)}}
            for q, a in SCORING_FAQ
        ],
    }
    return page(
        "/scoring/",
        "How SEO Agent Scores Websites | GEO and SEO Scoring",
        "See how SEO Agent scores websites for SEO and AI search. The GEO score is based on published studies from Princeton, Zyppy and Ahrefs.",
        "/scoring/",
        [("/", "Home"), ("/scoring/", "How scoring works")],
        body,
        extra_ld=faq_ld,
    )


# ---------------------------------------------------------------- blog
# Posts are markdown files in content/blog/<slug>.md with a metadata block on top:
#   ---
#   title: ...
#   description: ...
#   date: 2026-12-14
#   ---
# Each one becomes /blog/<slug>/, so the live URL carries no file extension. The
# markdown folder is source only and never ships; only the built HTML does.
REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BLOG_DIR = os.path.join(REPO_ROOT, "content", "blog")
BLOG_WPM = 220  # words a minute, a common average for reading web copy
BLOG_TITLE = "SEO Agent blog"
BLOG_DESC = "Notes on running SEO audits inside Claude Code: what the commands do, how the scoring works, and how SEO Agent compares with the alternatives."
RSS_LINK = '<link rel="alternate" type="application/rss+xml" title="SEO Agent blog" href="/blog/feed.xml" />\n    '
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]


def long_date(iso):
    """2026-12-14 becomes 14 December 2026."""
    y, m, d = (int(part) for part in iso.split("-"))
    return f"{d} {MONTHS[m - 1]} {y}"


def rfc822(iso):
    """A date the RSS spec accepts. Posts carry a date, not a time, so midday UTC is used."""
    import datetime

    y, m, d = (int(part) for part in iso.split("-"))
    return datetime.datetime(y, m, d, 12, 0, 0).strftime("%a, %d %b %Y %H:%M:%S +0000")


def read_post(path):
    """One post file: the metadata block, then the markdown body."""
    with open(path) as f:
        raw = f.read()
    if not raw.startswith("---"):
        sys.exit(f"{path}: the file must start with a --- metadata block")
    _, meta_block, body = raw.split("---", 2)
    post = {}
    for line in meta_block.strip().splitlines():
        if line.strip():
            key, _, value = line.partition(":")
            post[key.strip()] = value.strip()
    for required in ("title", "description", "date"):
        if not post.get(required):
            sys.exit(f"{path}: the metadata block needs a {required}")
    body = body.strip()
    # House style: no em dashes in anything a visitor reads.
    if "—" in body or "—" in post["title"] or "—" in post["description"]:
        sys.exit(f"{path}: em dash found. Use a comma, a colon or a new sentence.")
    post["slug"] = post.get("slug") or os.path.basename(path)[:-3]
    post["author"] = post.get("author") or "Dan Lowry"
    post["updated"] = post.get("updated") or post["date"]
    post["body"] = body
    post["path"] = f'/blog/{post["slug"]}/'
    prose_only = re.sub(r"```.*?```", "", body, flags=re.S)
    post["words"] = len(re.findall(r"[A-Za-z0-9'’-]+", prose_only))
    post["minutes"] = max(1, round(post["words"] / BLOG_WPM))
    return post


def load_posts():
    """Newest first. A post dated in the future is left unpublished, so a draft can sit in the folder."""
    if not os.path.isdir(BLOG_DIR):
        return []
    posts = [read_post(os.path.join(BLOG_DIR, f)) for f in sorted(os.listdir(BLOG_DIR)) if f.endswith(".md")]
    import datetime

    today = datetime.date.today().isoformat()
    live = [p for p in posts if p["date"] <= today]
    return sorted(live, key=lambda p: (p["date"], p["slug"]), reverse=True)


def render_markdown(text):
    try:
        import markdown
    except ImportError:
        sys.exit("The blog needs the markdown package. Install it with: pip3 install markdown")
    # No smartypants: it would turn -- into dashes the house style does not use.
    html_out = markdown.markdown(text, extensions=["extra", "sane_lists"], output_format="html")
    # Prices come from the constants at the top of this file, so a post never goes
    # stale when the price changes, and US visitors still see dollars.
    for token, value in (
        ("{{pro_price}}", sub_price()),
        ("{{pro_monthly}}", monthly()),
        ("{{pro_yearly}}", yearly()),
        ("{{pro_both}}", sub_both()),
    ):
        html_out = html_out.replace(token, value)
    # A wide table scrolls inside its own box rather than widening the page on a phone.
    html_out = html_out.replace("<table>", '<div class="post-table"><table>').replace("</table>", "</table></div>")
    return html_out


def post_byline(post, small=False):
    size = "text-xs" if small else "text-sm"
    dot = '<span aria-hidden="true">&middot;</span>'
    return (
        f'<div class="flex flex-wrap items-center gap-x-2.5 gap-y-1 {size} {P}">'
        f'<span>{e(post["author"])}</span>{dot}'
        f'<time datetime="{post["date"]}">{long_date(post["date"])}</time>{dot}'
        f'<span>{post["minutes"]} min read</span></div>'
    )


def post_card(post):
    return f"""<li class="group border-t border-stone-200 py-8 first:border-t-0 first:pt-0 dark:border-stone-800">
          <a href="{post["path"]}" class="block rounded-lg {FOCUS}">
            <h2 class="font-display text-2xl leading-snug font-normal text-balance text-stone-900 underline decoration-transparent underline-offset-4 transition-colors group-hover:decoration-stone-400 sm:text-3xl dark:text-white dark:group-hover:decoration-stone-500">{e(post["title"])}</h2>
            <p class="mt-3 max-w-2xl {P}">{e(post["description"])}</p>
          </a>
          <div class="mt-4">{post_byline(post, small=True)}</div>
        </li>"""


def blog_index(posts):
    body = hero(
        "Blog",
        "SEO Agent blog",
        "Notes on running SEO audits inside Claude Code: what the commands do, how the scoring works, and how SEO Agent compares with the alternatives.",
    )
    if posts:
        body += f'<section class="pb-16"><ul class="flex flex-col">{"".join(post_card(p) for p in posts)}</ul></section>'
    else:
        body += f'<section class="pb-16"><p class="{P}">The first posts are on their way.</p></section>'
    body += cta()
    blog_ld = {
        "@context": "https://schema.org",
        "@type": "Blog",
        "name": BLOG_TITLE,
        "description": BLOG_DESC,
        "url": f"{SITE}/blog/",
        "publisher": {"@type": "Organization", "name": "SEO Agent", "url": f"{SITE}/"},
        "blogPost": [
            {
                "@type": "BlogPosting",
                "headline": p["title"],
                "description": p["description"],
                "datePublished": p["date"],
                "url": SITE + p["path"],
            }
            for p in posts
        ],
    }
    return page(
        "/blog/",
        "SEO Agent Blog | SEO Audits in Claude Code",
        BLOG_DESC,
        "/blog/",
        [("/", "Home"), ("/blog/", "Blog")],
        body,
        extra_ld=blog_ld,
        head_extra=RSS_LINK,
    )


def blog_post_page(post, others):
    author_ld = {"@type": "Person", "name": post["author"]}
    if post["author"] == "Dan Lowry":
        author_ld["url"] = "https://linkedin.com/in/dan-lowry-seo"
        author_ld["jobTitle"] = "SEO consultant"
    post_ld = {
        "@context": "https://schema.org",
        "@type": "BlogPosting",
        "headline": post["title"],
        "description": post["description"],
        "datePublished": post["date"],
        "dateModified": post["updated"],
        "wordCount": post["words"],
        "inLanguage": "en-GB",
        "author": author_ld,
        "publisher": {
            "@type": "Organization",
            "name": "SEO Agent",
            "url": f"{SITE}/",
            "logo": {"@type": "ImageObject", "url": f"{SITE}/assets/brand/seo-agent-logo-512.png"},
        },
        "mainEntityOfPage": {"@type": "WebPage", "@id": SITE + post["path"]},
        "image": SITE + OG_IMAGE_PATH,
        "isPartOf": {"@type": "Blog", "name": BLOG_TITLE, "url": f"{SITE}/blog/"},
    }
    # The bar is driven by the scroll position of the page itself (CSS), so it needs no content.
    POST_LASTMOD[post["path"]] = post["updated"]
    body = '<div class="read-progress" aria-hidden="true"></div>'
    body += f"""
      <article class="pt-8 pb-4">
        <p class="prompt font-mono text-sm text-stone-600 dark:text-stone-400">Blog</p>
        <h1 class="mt-5 max-w-3xl font-display text-4xl leading-[1.08] font-normal tracking-[-0.015em] text-balance text-stone-950 sm:text-[3.25rem] dark:text-white">{e(post["title"])}</h1>
        <p class="mt-5 max-w-2xl text-lg {P}">{e(post["description"])}</p>
        <div class="mt-7 border-t border-stone-200 pt-5 dark:border-stone-800">{post_byline(post)}</div>
        <div class="post-body mt-10 max-w-2xl">{render_markdown(post["body"])}</div>
      </article>"""
    if others:
        cards = "".join(
            f'<li class="{CARD}"><a href="{o["path"]}" class="block rounded-lg {FOCUS}">'
            f'<h3 class="font-medium text-balance text-stone-900 dark:text-white">{e(o["title"])}</h3>'
            f'<p class="mt-2 text-sm {P}">{e(o["description"])}</p></a>'
            f'<div class="mt-3">{post_byline(o, small=True)}</div></li>'
            for o in others[:2]
        )
        body += section("More from the blog", f'<ul class="grid gap-4 sm:grid-cols-2">{cards}</ul>')
    body += f'<p class="pb-12 text-sm"><a href="/blog/" class="{LINK} inline-block py-3.5">All posts</a></p>'
    body += cta()
    return page(
        post["path"],
        f'{post["title"]} | SEO Agent',
        post["description"],
        "/blog/",
        [("/", "Home"), ("/blog/", "Blog"), (post["path"], post["title"])],
        body,
        extra_ld=post_ld,
        og_type="article",
        head_extra=RSS_LINK,
    )


POST_LASTMOD = {}


def write_feed(posts):
    """RSS, so readers and newsletter tools can follow the blog."""
    items = ""
    for p in posts:
        link = SITE + p["path"]
        items += (
            f"    <item>\n      <title>{e(p['title'])}</title>\n      <link>{link}</link>\n"
            f"      <guid isPermaLink=\"true\">{link}</guid>\n"
            f"      <description>{e(p['description'])}</description>\n"
            f"      <dc:creator>{e(p['author'])}</dc:creator>\n"
            f"      <pubDate>{rfc822(p['date'])}</pubDate>\n    </item>\n"
        )
    built = rfc822(posts[0]["date"]) if posts else rfc822(UPDATED)
    feed = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom" xmlns:dc="http://purl.org/dc/elements/1.1/">\n'
        f"  <channel>\n    <title>{e(BLOG_TITLE)}</title>\n    <link>{SITE}/blog/</link>\n"
        f"    <description>{e(BLOG_DESC)}</description>\n    <language>en-gb</language>\n"
        f"    <lastBuildDate>{built}</lastBuildDate>\n"
        f'    <atom:link href="{SITE}/blog/feed.xml" rel="self" type="application/rss+xml" />\n'
        f"{items}  </channel>\n</rss>\n"
    )
    out = os.path.join(SRC, "public", "blog")
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "feed.xml"), "w") as f:
        f.write(feed)



paths = []
paths.append(home_page())
paths.append(pricing_page())
paths.append(download_page())
paths.append(commands_hub())
paths.append(integrations_page())
paths.append(white_label_page())
paths.append(scoring_page())
paths.append(compare_agents_page())
paths.append(compare_tools_page())
paths.append(audit_request_page())
for cmd in COMMANDS:
    paths.append(command_page(cmd))
paths.append(install_page())
paths.append(faq_page())
paths.append(terms_page())
paths.append(refunds_page())
paths.append(privacy_page())
BLOG_POSTS = load_posts()
paths.append(blog_index(BLOG_POSTS))
for i, post in enumerate(BLOG_POSTS):
    paths.append(blog_post_page(post, BLOG_POSTS[:i] + BLOG_POSTS[i + 1 :]))
write_feed(BLOG_POSTS)
thanks_page()
not_found_page()
reddit_page()
agencies_page()
seo_audit_tool_page()
paths = [p for p in paths if p]

os.makedirs(os.path.join(SRC, "public"), exist_ok=True)
with open(os.path.join(SRC, "public", "sitemap.xml"), "w") as f:
    f.write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n')
    for p in paths:
        f.write(f"  <url><loc>{SITE}{p}</loc><lastmod>{POST_LASTMOD.get(p, UPDATED)}</lastmod></url>\n")
    f.write("</urlset>\n")
with open(os.path.join(SRC, "public", ".htaccess"), "w") as f:
    f.write("ErrorDocument 404 /404/index.html\n")
with open(os.path.join(SRC, "public", "robots.txt"), "w") as f:
    f.write(f"User-agent: *\nAllow: /\n\nSitemap: {SITE}/sitemap.xml\n")

print("\n".join(paths))
