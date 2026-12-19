"""Tes bookmarklet di index.html terhadap Instagram palsu: tidak menyentuh akun asli.

Jalankan: .venv/bin/python test_bookmarklet.py [folder-screenshot]
"""

import json
import re
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

HERE = Path(__file__).parent
SRC = re.search(r'<script type="text/plain" id="src">(.*?)</script>', (HERE / "index.html").read_text(), re.S).group(1)
CSP = "script-src 'nonce-x' 'self'; style-src 'self' 'unsafe-inline'"
# Tiru dark mode Instagram: warna terang dipasang langsung ke elemen, bukan diwariskan.
DARK = "<style>:root{color-scheme:dark} h2,label,li,div,span{color:#f5f5f5}</style>"

# Profil palsu: followed_by_viewer berubah jadi False kalau tombol Unfollow di popup diklik.
PROFILES = {n: {"id": i, "followed_by_viewer": True} for n, i in
            [("u2", "2"), ("u4", "4"), ("u7", "7"), ("u8", "8"), ("u9", "9"), ("u10", "10"), ("priv", "11")]}
PROFILES["u3"] = {"id": "3", "followed_by_viewer": False}
unfollowed = []

# Halaman profil palsu. u8: Instagram memblokir. u9: klik tidak berefek. u10: tombol Following tidak ada.
# priv: akun privat, butuh konfirmasi kedua.
PROFILE_PAGE = """<!DOCTYPE html><html><body><header><button id="f">LABEL</button><a href="#">12 following</a></header>
<script nonce="x">
const name = location.pathname.split('/')[1];
const f = document.getElementById('f');
if (name === 'u10') f.remove();
const dialog = (label, onclick) => {
  const d = document.createElement('div'); d.setAttribute('role', 'dialog');
  const b = document.createElement('div'); b.setAttribute('role', 'button'); b.textContent = label;
  b.onclick = () => { d.remove(); onclick(); };
  d.append(b); document.body.append(d);
};
const kirim = () => fetch('/mock/unfollow/' + name, {method: 'POST'}).then(r => r.text()).then(t => {
  if (t === 'blocked') { const p = document.createElement('p'); p.textContent = 'Try Again Later'; document.body.append(p); }
  else if (t === 'ok') f.textContent = 'Follow';
});
const unfollow = name === 'u7' || name === 'priv' ? 'Batal Mengikuti' : 'Unfollow';
f.onclick = () => dialog(unfollow, () => name === 'priv' ? dialog(unfollow, kirim) : kirim());
</script></body></html>"""


# Dialog Followers palsu di /me/followers/. u3 sudah berhenti follow, jadi tidak ada di dialog.
# u23 ikut muncul saat mencari "u2": tombol Remove miliknya tidak boleh tersentuh.
FOLLOWER_ROWS = ["u2", "u23"]
PIC = "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg'/%3E"
removed = []
# Seperti layout mobile Instagram: profil dan URL /followers/ sama-sama hanya menampilkan profil. Daftarnya muncul setelah
# link followers diklik, dan klik itu tidak melakukan apa-apa kalau URL-nya sudah /followers/.
# Link tanpa href (dicari lewat teks), dan klik baru bekerja 1 detik setelah halaman dimuat (React belum siap).
PROFILE_ME_PAGE = """<!DOCTYPE html><html><body><header>me</header>
<input type="file" hidden><a role="link" id="fl"><span>2</span> followers</a>
<script nonce="x">
setTimeout(() => document.getElementById('fl').onclick = e => {
e.preventDefault();
if (location.pathname === '/me/followers/' || document.querySelector('main')) return;
history.pushState(null, '', '/me/followers/');
document.body.insertAdjacentHTML('beforeend', '<main><input placeholder="Search"><div id="rows"></div></main>');
const all = ALL, rows = document.getElementById('rows');
const render = q => {
  const hits = all.filter(n => n.startsWith(q));
  rows.replaceChildren(...hits.map(n => {
    const r = document.createElement('div');
    r.innerHTML = `<a href="/${n}/">${n}</a><div role="button">Remove</div>`;
    r.lastChild.onclick = () => {
      const d = document.createElement('div'); d.setAttribute('role', 'dialog');
      d.innerHTML = '<p>Remove follower?</p><button>Remove</button>';
      d.querySelector('button').onclick = () => fetch('/mock/remove/' + n, {method: 'POST'})
        .then(() => { d.remove(); all.splice(all.indexOf(n), 1); render(q); });
      document.body.append(d);
    };
    return r;
  }));
  if (!hits.length) rows.textContent = 'No results found.';
};
document.querySelector('main input').addEventListener('input', e => setTimeout(() => render(e.target.value), 300));
render('');
}, 1000);
</script></body></html>"""


def handle(route):
    url, req = route.request.url, route.request
    path = url.split("instagram.com", 1)[1]
    if "/friendships/1/followers/" in url:
        body = {"users": [{"pk": 2, "username": "u2"}, {"pk": 3, "username": "u3", "full_name": "Budi Santoso", "profile_pic_url": PIC}]}
    elif "/friendships/1/following/" in url:
        body = ({"users": [{"pk": 5, "username": "u5", "is_verified": True}, {"pk": 7, "username": "u7"}]}
                if "max_id=p2" in url else
                {"users": [{"pk": 2, "username": "u2"}, {"pk": 4, "username": "u4"}], "next_max_id": "p2"})
    elif "web_profile_info" in url:
        # Di Instagram asli endpoint ini tidak mengembalikan data untuk bookmarklet: jangan sampai dipakai lagi.
        return route.fulfill(status=404, body="{}")
    elif path.startswith("/mock/unfollow/"):
        name = path.rsplit("/", 1)[1]
        if name == "u8":
            return route.fulfill(body="blocked")
        if name == "u9":
            return route.fulfill(body="noop")
        PROFILES[name]["followed_by_viewer"] = False
        unfollowed.append(name)
        return route.fulfill(body="ok")
    elif path.startswith("/mock/remove/"):
        name = path.rsplit("/", 1)[1]
        FOLLOWER_ROWS.remove(name)
        removed.append(name)
        return route.fulfill(body="ok")
    elif path in ("/me/", "/me/followers/"):
        return route.fulfill(content_type="text/html", body=PROFILE_ME_PAGE.replace("ALL", json.dumps(FOLLOWER_ROWS)),
                             headers={"content-security-policy": CSP})
    elif path == "/":
        return route.fulfill(content_type="text/html",
                             body=f'<html><head>{DARK}</head><body>instagram palsu <a href="/me/"><svg></svg><span style="display:none">Profile</span></a></body></html>',
                             headers={"content-security-policy": CSP})
    else:
        name = path.strip("/").lower()
        if name not in PROFILES:
            return route.fulfill(content_type="text/html", body="<html><body><h2>Sorry, this page isn't available.</h2></body></html>",
                                 headers={"content-security-policy": CSP})
        following = "Diikuti" if name == "u7" else "Following"
        label = following if PROFILES[name]["followed_by_viewer"] else "Follow"
        return route.fulfill(content_type="text/html", body=PROFILE_PAGE.replace("LABEL", label), headers={"content-security-policy": CSP})
    route.fulfill(content_type="application/json", body=json.dumps(body))


def main(shots: str | None = None) -> None:
    with sync_playwright() as p:
        browser = p.chromium.launch()
        ctx = browser.new_context(viewport={"width": 1100, "height": 800})
        ctx.add_cookies([{"name": n, "value": v, "domain": "www.instagram.com", "path": "/"}
                         for n, v in {"ds_user_id": "1", "csrftoken": "tok"}.items()])
        ctx.route("https://www.instagram.com/**", handle)
        page = ctx.new_page()
        page.clock.install()
        page.goto("https://www.instagram.com/")
        page.evaluate(SRC)

        def run_until(text):
            for _ in range(1500):
                if text in page.inner_text("#igu-status"):
                    return
                page.clock.run_for(250)
                time.sleep(0.01)
            raise AssertionError(f"tidak muncul: {text!r}, status: {page.inner_text('#igu-status')!r}")

        def rows():
            return [li.query_selector(".nm").inner_text() for li in page.query_selector_all("#igu-list li")]

        def results():
            return [li.query_selector(".r").inner_text() for li in page.query_selector_all("#igu-list li")]

        def pakai(text):
            # "Atau pakai daftar sendiri" menutup sendiri begitu list muncul.
            if not page.is_visible("#igu-ta"):
                page.click("#igu summary")
            page.fill("#igu-ta", text)
            page.click("#igu-pakai")

        def unfollow_dicentang():
            page.click("#igu-go")
            assert page.evaluate("document.activeElement.id") == "igu-yes"
            page.click("#igu-yes")

        # Panel terbuka dengan fokus di tombol Cek, dan Escape menutupnya.
        assert page.evaluate("document.activeElement.id") == "igu-cek"
        page.keyboard.press("Escape")
        assert page.query_selector("#igu") is None
        page.evaluate(SRC)

        # Mode cek: u4 dan u7 tidak follow balik, u5 terverifikasi tidak dicentang dan diberi badge.
        page.click("#igu-cek")
        run_until("3 akun tidak follow balik")
        assert rows() == ["@u4", "@u5", "@u7"], rows()
        assert [c.is_checked() for c in page.query_selector_all("#igu-list input")] == [True, False, True]
        badges = [li.query_selector("svg.vf") is not None for li in page.query_selector_all("#igu-list li")]
        assert badges == [False, True, False], badges
        for sel in ["#igu h2", "#igu-list label", "#igu .listbox label.row"]:
            color = page.eval_on_selector(sel, "e => getComputedStyle(e).color")
            assert color == "rgb(29, 29, 31)", (sel, color)
        if shots:
            page.screenshot(path=f"{shots}/panel-1-cek.png")

        # Batal tidak membuka popup.
        page.click("#igu-go")
        if shots:
            page.screenshot(path=f"{shots}/panel-2-konfirmasi.png")
        page.click("#igu-no")
        assert len(ctx.pages) == 1 and page.is_visible("#igu-go")

        unfollow_dicentang()
        run_until("Selesai.")
        assert unfollowed == ["u4", "u7"], unfollowed
        assert results() == ["di-unfollow", "", "di-unfollow"], results()
        assert len(ctx.pages) == 1, "popup harus ditutup setelah selesai"
        assert page.evaluate("JSON.parse(localStorage['igu-day']).n") == 2

        # Mode daftar: @, URL, komentar, duplikat, akun yang sudah diproses, akun privat, dan teks ngawur.
        page.click("#igu summary")
        pakai("@u2\nhttps://www.instagram.com/u3/?igsh=x\n# komentar u9\nu4\nnama!!\nzz_tidak_ada\nU2\npriv\nu8")
        assert rows() == ["@u2", "@u3", "@zz_tidak_ada", "@priv", "@u8"], rows()
        status = page.inner_text("#igu-status")
        assert "1 akun sudah pernah diproses" in status and "nama!!" in status, status
        unfollow_dicentang()
        run_until("diblokir")
        if shots:
            page.screenshot(path=f"{shots}/panel-3-blokir.png")
        assert unfollowed == ["u4", "u7", "u2", "priv"], unfollowed
        assert results() == ["di-unfollow", "dilewati (tidak di-follow)", "dilewati (akun tidak ada)", "di-unfollow", "gagal"], results()
        assert "u8" not in page.evaluate("localStorage['igu-done']")

        # Klik tidak berefek, dan tombol Following tidak ada: error yang jelas, bukan "di-unfollow".
        pakai("u9")
        unfollow_dicentang()
        run_until("Tombol masih Following setelah diklik")
        pakai("u10")
        unfollow_dicentang()
        run_until("Tombol Following tidak muncul")
        assert "u9" not in unfollowed and "u10" not in unfollowed

        # Mode remove: semua followers tampil tanpa centang, dan memakai jatah harian yang sama.
        done_before = page.evaluate("localStorage['igu-done']")
        page.click("#igu-semua")
        run_until("2 followers")
        assert rows() == ["@u2", "@u3"], rows()
        assert not any(c.is_checked() for c in page.query_selector_all("#igu-list input"))
        assert page.inner_text("#igu-go") == "Remove yang dicentang"
        # Foto profil dari profile_pic_url, dimuat lazy. Tanpa foto: lingkaran kosong supaya baris tetap sejajar.
        avs = [li.query_selector(".av") for li in page.query_selector_all("#igu-list li")]
        assert [a.evaluate("e => e.tagName") for a in avs] == ["SPAN", "IMG"]
        assert avs[1].get_attribute("src") == PIC and avs[1].get_attribute("loading") == "lazy"
        page.click("#igu-go")
        assert "Belum ada akun yang dicentang" in page.inner_text("#igu-status")
        # Cari lewat nama lengkap, lalu Centang semua hanya mengenai yang tampil.
        page.fill("#igu-cari", "budi")
        visible = [li.query_selector(".nm").inner_text() for li in page.query_selector_all("#igu-list li") if li.is_visible()]
        assert visible == ["@u3"], visible
        page.check("#igu-all")
        assert [c.is_checked() for c in page.query_selector_all("#igu-list input")] == [False, True]
        page.fill("#igu-cari", "")
        page.query_selector("#igu-list input").check()
        page.click("#igu-go")
        assert page.inner_text("#igu-yes") == "Ya, mulai remove"
        assert "Remove 2 akun dari followers-mu" in page.inner_text("#igu .ask")
        page.click("#igu-yes")
        run_until("Selesai.")
        assert removed == ["u2"], removed
        assert FOLLOWER_ROWS == ["u23"], FOLLOWER_ROWS
        assert results() == ["di-remove", "dilewati (bukan follower lagi)"], results()
        assert page.evaluate("JSON.parse(localStorage['igu-day']).n") == 5
        assert page.evaluate("localStorage['igu-done']") == done_before, "remove tidak boleh mengisi igu-done"
        if shots:
            page.screenshot(path=f"{shots}/panel-4-remove.png")

        # Batas harian.
        page.evaluate("localStorage['igu-day'] = JSON.stringify({date: new Date().toDateString(), n: 60})")
        page.click("#igu .x")
        assert len(ctx.pages) == 1
        page.evaluate(SRC)
        page.click("#igu summary")
        pakai("u8")
        page.click("#igu-go")
        assert "Batas 60 akun hari ini" in page.inner_text("#igu-status")
        assert page.is_hidden("#igu-yes")

        # Halaman install: tanpa error console, tombol berisi kode, tanpa scroll ke samping di HP.
        errors = []
        pg = browser.new_page()
        pg.on("console", lambda m: m.type == "error" and errors.append(m.text))
        pg.on("pageerror", lambda e: errors.append(str(e)))
        pg.on("dialog", lambda d: d.accept())
        for width, hp_visible in [(1440, False), (1100, False), (390, True), (320, True)]:
            pg.set_viewport_size({"width": width, "height": 800})
            pg.goto((HERE / "index.html").as_uri())
            assert pg.get_attribute("#bm", "href").startswith("javascript:")
            assert pg.evaluate("document.documentElement.scrollWidth <= innerWidth"), f"overflow di {width}px"
            assert pg.is_visible(".hp") == hp_visible, width
            assert pg.is_visible("#bm") != hp_visible
            if hp_visible:
                pg.evaluate("Object.defineProperty(navigator, 'clipboard', {value: {writeText: s => window.copied = s}})")
                pg.click("#share")
                assert pg.evaluate("window.copied") == "https://followback.adiprasetya.my.id/"
            else:
                pg.click(".install summary")
                assert pg.input_value("#kode") == pg.get_attribute("#bm", "href")
                pg.click("#copy")
                pg.wait_for_function("document.getElementById('copy-status').textContent.length > 0")
                assert pg.evaluate("document.documentElement.scrollWidth <= innerWidth"), f"overflow di {width}px (details terbuka)"
            if shots:
                pg.screenshot(path=f"{shots}/install-{width}.png", full_page=True)
        assert not errors, errors
        browser.close()
    print("OK: semua tes bookmarklet lolos")


if __name__ == "__main__":
    import sys
    main(sys.argv[1] if len(sys.argv) > 1 else None)
