const app = document.getElementById('app');
const topbar = document.getElementById('topbar');
const state = { eposta: null };
let activeTimer = null;
let girisEposta = null;

const KAYNAK_SIRASI = ['web', 'haber', 'sosyal', 'sizinti', 'llm'];
const ASAMA_METIN = {
  web: 'Web taranıyor', haber: 'Haberler taranıyor', sosyal: 'Sosyal medya taranıyor',
  sizinti: 'Veri sızıntıları kontrol ediliyor', llm: 'Yapay zekâ modellerine soruluyor',
};
const KAYNAK_ETIKET = { web: 'Web', haber: 'Haber', sosyal: 'Sosyal Medya', sizinti: 'Veri Sızıntısı', llm: 'Yapay Zekâ' };
const RISK_ETIKET = { yok: 'Risk yok', eski_icerik: 'Eski içerik', itibar: 'İtibar riski', veri_ifsasi: 'Veri ifşası' };
const DOGRULUK_ETIKET = { dogru: 'Doğru', yanlis: 'Yanlış', supheli: 'Şüpheli' };
const DUYGU_ETIKET = { olumlu: 'Olumlu', olumsuz: 'Olumsuz', notr: 'Nötr' };
const AKSIYON_ETIKET = {
  kaldirma_talebi: 'Kaldırma talebi', arama_motoru: 'Arama motoru talebi',
  kvkk: 'KVKK başvurusu', anti_seo: 'Anti-SEO önerisi', gizlilik: 'Gizlilik ayarı önerisi',
};

function escapeHtml(s) {
  return String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
}

async function api(path, { method = 'GET', body } = {}) {
  const res = await fetch(path, {
    method,
    headers: body ? { 'Content-Type': 'application/json' } : undefined,
    body: body ? JSON.stringify(body) : undefined,
  });
  let data = null;
  try { data = await res.json(); } catch (_) { /* boş yanıt */ }
  if (!res.ok) throw new Error((data && data.detail) || `İstek başarısız (${res.status})`);
  return data;
}

function toast(msg) {
  const el = document.getElementById('toast');
  el.textContent = msg;
  el.classList.add('show');
  clearTimeout(el._t);
  el._t = setTimeout(() => el.classList.remove('show'), 2200);
}

function showTopbar(show) { topbar.hidden = !show; }

function setActiveNav(route) {
  document.querySelectorAll('#topnav a').forEach((a) => a.classList.toggle('on', a.dataset.route === route));
}

// ---------- Ekran 1: Giriş ----------
function renderGiris() {
  app.innerHTML = `
    <div class="card" style="max-width:420px;margin:2.5rem auto 0;">
      <div class="wordmark" style="margin-bottom:1.6rem;justify-content:center;">
        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5"><path d="M4 4.5h11.5a2.5 2.5 0 0 1 2.5 2.5v14l-14-3.6a2.5 2.5 0 0 1-2-2.45V4.5z"/><path d="M4 4.5A2.5 2.5 0 0 1 6.5 2H18a2 2 0 0 1 2 2"/></svg>
        <span>Amel Defteri</span>
      </div>
      <div id="giris-adim1">
        <label class="field-label" for="giris-eposta">E-posta</label>
        <input class="field" id="giris-eposta" type="email" placeholder="ornek@eposta.com" autocomplete="email">
        <button class="btn block" id="giris-gonder" style="margin-top:1rem;">Kod gönder</button>
        <p class="error" id="giris-hata1" hidden></p>
        <p class="why"><b>Neden kod istiyoruz?</b> Bu defter sadece sahibine açılır — kimse başka birini araştırmak için kullanamaz.</p>
      </div>
      <div id="giris-adim2" hidden>
        <p class="lede" id="giris-kime" style="margin-bottom:1rem;"></p>
        <label class="field-label" for="giris-kod">6 haneli kod</label>
        <input class="field mono" id="giris-kod" inputmode="numeric" maxlength="6" placeholder="••••••">
        <button class="btn block" id="giris-dogrula" style="margin-top:1rem;">Doğrula</button>
        <p class="error" id="giris-hata2" hidden></p>
        <button class="btn secondary block" id="giris-tekrar" style="margin-top:.6rem;">Kodu yeniden gönder</button>
      </div>
    </div>
  `;

  document.getElementById('giris-gonder').onclick = async () => {
    const eposta = document.getElementById('giris-eposta').value.trim();
    const hata = document.getElementById('giris-hata1');
    hata.hidden = true;
    if (!eposta) { hata.textContent = 'E-posta gir.'; hata.hidden = false; return; }
    try {
      const yanit = await api('/giris', { method: 'POST', body: { eposta } });
      if (yanit.detay === 'dogrulandi') {
        state.eposta = eposta;
        location.hash = '#/profil';
        return;
      }
      girisEposta = eposta;
      document.getElementById('giris-kime').textContent = `${eposta} adresine bir kod gönderdik.`;
      document.getElementById('giris-adim1').hidden = true;
      document.getElementById('giris-adim2').hidden = false;
      document.getElementById('giris-kod').focus();
    } catch (e) {
      hata.textContent = e.message; hata.hidden = false;
    }
  };

  document.getElementById('giris-dogrula').onclick = async () => {
    const kod = document.getElementById('giris-kod').value.trim();
    const hata = document.getElementById('giris-hata2');
    hata.hidden = true;
    try {
      await api('/dogrula', { method: 'POST', body: { eposta: girisEposta, kod } });
      state.eposta = girisEposta;
      location.hash = '#/profil';
    } catch (e) {
      hata.textContent = e.message; hata.hidden = false;
    }
  };

  document.getElementById('giris-tekrar').onclick = async () => {
    try { await api('/giris', { method: 'POST', body: { eposta: girisEposta } }); toast('Kod yeniden gönderildi.'); }
    catch (e) { toast(e.message); }
  };
}

// ---------- Ekran 2: Profil ----------
function renderProfil() {
  app.innerHTML = `
    <h1>Defterini çıkarmadan önce, seni tanıyalım.</h1>
    <p class="lede">${escapeHtml(state.eposta)} olarak giriş yaptın.</p>
    <div class="card" style="margin-top:1.3rem;">
      <label class="field-label" for="profil-ad">Ad Soyad</label>
      <input class="field" id="profil-ad" placeholder="Ad Soyad">
      <div style="height:1.1rem;"></div>
      <label class="field-label">Kullanıcı adları <span style="color:var(--ink-faint);">(Enter'la ekle, isteğe bağlı)</span></label>
      <div class="chipbox" id="profil-chipbox">
        <input id="profil-adlar-input" placeholder="kullanici_adi">
      </div>
      <div style="height:1.1rem;"></div>
      <label class="field-label">Okul <span style="color:var(--ink-faint);">(zorunlu — aynı isimli başkalarından ayırt eder)</span></label>
      <div class="grid2" style="display:grid;grid-template-columns:1fr 1fr;gap:.6rem;">
        <select class="field" id="profil-il"><option value="">İl seç…</option></select>
        <select class="field" id="profil-universite" disabled><option value="">Önce il seç</option></select>
      </div>
      <div style="height:.6rem;"></div>
      <select class="field" id="profil-bolum" disabled><option value="">Önce üniversite seç</option></select>
      <div style="height:1.1rem;"></div>
      <label class="field-label" for="profil-meslek">Meslek <span style="color:var(--ink-faint);">(isteğe bağlı)</span></label>
      <input class="field" id="profil-meslek" placeholder="Örn: yazılım mühendisi, öğretmen...">
      <button class="btn block" id="profil-basla" style="margin-top:1.4rem;">Taramayı başlat</button>
      <p class="error" id="profil-hata" hidden></p>
    </div>
  `;

  let universiteVerisi = null;
  const ilSelect = document.getElementById('profil-il');
  const universiteSelect = document.getElementById('profil-universite');
  const bolumSelect = document.getElementById('profil-bolum');

  api('/universiteler').then((veri) => {
    universiteVerisi = veri;
    for (const il of veri.iller) {
      ilSelect.innerHTML += `<option value="${escapeHtml(il)}">${escapeHtml(il)}</option>`;
    }
  }).catch(() => { /* veri gelmezse okul alanlari bos/pasif kalir, kullanici meslekle devam edebilir */ });

  ilSelect.addEventListener('change', () => {
    const universiteler = (universiteVerisi?.universiteler[ilSelect.value]) || [];
    universiteSelect.innerHTML = '<option value="">Üniversite seç…</option>' +
      universiteler.map((u) => `<option value="${escapeHtml(u.id)}">${escapeHtml(u.ad)}</option>`).join('');
    universiteSelect.disabled = !ilSelect.value;
    bolumSelect.innerHTML = '<option value="">Önce üniversite seç</option>';
    bolumSelect.disabled = true;
  });

  universiteSelect.addEventListener('change', () => {
    const bolumler = (universiteVerisi?.bolumler[universiteSelect.value]) || [];
    bolumSelect.innerHTML = '<option value="">Bölüm seç…</option>' +
      bolumler.map((b) => `<option value="${escapeHtml(b)}">${escapeHtml(b)}</option>`).join('');
    bolumSelect.disabled = !universiteSelect.value;
  });

  const adlar = [];
  const chipbox = document.getElementById('profil-chipbox');
  const input = document.getElementById('profil-adlar-input');

  function renderChips() {
    chipbox.querySelectorAll('.chip').forEach((c) => c.remove());
    adlar.forEach((ad, i) => {
      const chip = document.createElement('span');
      chip.className = 'chip';
      chip.innerHTML = `${escapeHtml(ad)} <button type="button" aria-label="kaldır">×</button>`;
      chip.querySelector('button').onclick = () => { adlar.splice(i, 1); renderChips(); };
      chipbox.insertBefore(chip, input);
    });
  }

  input.addEventListener('keydown', (e) => {
    if (e.key === 'Enter' && input.value.trim()) {
      e.preventDefault();
      adlar.push(input.value.trim());
      input.value = '';
      renderChips();
    }
  });

  document.getElementById('profil-basla').onclick = async () => {
    const ad_soyad = document.getElementById('profil-ad').value.trim();
    const hata = document.getElementById('profil-hata');
    hata.hidden = true;
    if (!ad_soyad) { hata.textContent = 'Ad soyad gir.'; hata.hidden = false; return; }
    const ilAdi = ilSelect.value;
    const universiteAdi = universiteSelect.selectedOptions[0]?.textContent || '';
    const bolumAdi = bolumSelect.value;
    const meslek = document.getElementById('profil-meslek').value.trim();
    if (!ilAdi || !universiteSelect.value || !bolumAdi) {
      hata.textContent = 'Okul (il + üniversite + bölüm) zorunlu — aynı isimli başkalarından seni ayırt etmek için gerekli.';
      hata.hidden = false;
      return;
    }
    const ek_bilgi = `İl: ${ilAdi}, Üniversite: ${universiteAdi}, Bölüm: ${bolumAdi}` + (meslek ? `, Meslek: ${meslek}` : '');
    try {
      const r = await api('/tarama', { method: 'POST', body: { ad_soyad, kullanici_adlari: adlar, eposta: state.eposta, ek_bilgi } });
      location.hash = `#/ilerleme/${r.tarama_id}`;
    } catch (e) {
      hata.textContent = e.message; hata.hidden = false;
    }
  };
}

// ---------- Ekran 3: Tarama ilerlemesi ----------
async function renderIlerleme(id) {
  app.innerHTML = `
    <span class="eyebrow">Tarama #${id}</span>
    <h1 style="margin-top:.4rem;">Defterin çıkarılıyor.</h1>
    <p class="lede">Kaynakları sırayla tarıyoruz; bir kaynakta sorun olsa da diğerleri devam eder.</p>
    <div class="stage-list" id="stage-list"></div>
    <div id="ilerleme-hata" hidden class="error" style="margin-top:1.5rem;"></div>
  `;

  function renderStages(t) {
    const hataliAsamalar = (t.hatalar || []).map((h) => h.split(':')[0].trim());
    const simdikiIndex = KAYNAK_SIRASI.indexOf(t.asama);
    document.getElementById('stage-list').innerHTML = KAYNAK_SIRASI.map((k, i) => {
      let durum, metin;
      if (hataliAsamalar.includes(k)) { durum = 'hata'; metin = 'hata'; }
      else if (t.durum === 'bitti' || t.durum === 'hata') { durum = 'tamam'; metin = 'tamamlandı'; }
      else if (t.durum === 'bekliyor') { durum = 'bekliyor'; metin = 'bekliyor'; }
      else if (i < simdikiIndex) { durum = 'tamam'; metin = 'tamamlandı'; }
      else if (i === simdikiIndex) { durum = 'calisiyor'; metin = 'taranıyor'; }
      else { durum = 'bekliyor'; metin = 'bekliyor'; }
      return `<div class="stage ${durum}"><span class="dot"></span><span class="label">${ASAMA_METIN[k]}</span><span class="state">${metin}</span></div>`;
    }).join('');
  }

  async function tick() {
    let t;
    try { t = await api(`/tarama/${id}`); } catch (e) { return; }
    renderStages(t);
    if (t.durum === 'bitti') {
      clearInterval(activeTimer);
      location.hash = `#/defterim/${id}`;
    } else if (t.durum === 'hata') {
      clearInterval(activeTimer);
      const el = document.getElementById('ilerleme-hata');
      el.hidden = false;
      el.textContent = 'Tarama tamamlanamadı: ' + (t.hatalar || []).join('; ');
    }
  }

  await tick();
  activeTimer = setInterval(tick, 1500);
}

// ---------- Ekran 4: Defterim ----------
async function renderDefterim(id) {
  app.innerHTML = `<div class="loading">Yükleniyor…</div>`;
  let t;
  try { t = await api(`/tarama/${id}`); } catch (e) { app.innerHTML = `<p class="error">${escapeHtml(e.message)}</p>`; return; }

  if (t.durum !== 'bitti') {
    app.innerHTML = `<p class="lede">Bu tarama henüz tamamlanmadı (${escapeHtml(t.durum)}).</p><a class="btn" href="#/ilerleme/${t.tarama_id}">İlerlemeyi gör</a>`;
    return;
  }

  const kaynaklar = [...new Set(t.kayitlar.map((k) => k.kaynak))];
  const riskler = [...new Set(t.kayitlar.map((k) => k.risk).filter(Boolean))];
  let filtreKaynak = 'tumu';
  let filtreRisk = 'tumu';

  const bantRengi = t.risk_skoru == null ? 'var(--line)' : t.risk_skoru < 25 ? 'var(--good)' : t.risk_skoru < 55 ? 'var(--warn)' : 'var(--bad)';
  const skorYorum = t.risk_skoru == null ? '' : t.risk_skoru < 25 ? 'düşük risk' : t.risk_skoru < 55 ? 'orta risk' : 'yüksek risk';

  app.innerHTML = `
    <div class="defterim-head">
      <span class="eyebrow">Defterim · Tarama #${t.tarama_id}</span>
      <button class="btn secondary small yazdir no-print">Raporu yazdır / PDF olarak kaydet</button>
    </div>
    <div class="score-row" style="margin-top:.5rem;">
      <span class="score">${t.risk_skoru ?? '—'}</span><span class="score-label">/ 100 · ${skorYorum}</span>
    </div>
    <div class="score-bar"><span style="width:${t.risk_skoru ?? 0}%;background:${bantRengi};"></span></div>
    ${t.risk_skoru_tovbe_sonrasi != null && t.risk_skoru_tovbe_sonrasi !== t.risk_skoru ? `<p class="score-notice">"Yapıldı" işaretlenen tövbe önerileri hariç tutulursa risk skoru <strong>${t.risk_skoru_tovbe_sonrasi}</strong>/100 olur.</p>` : ''}
    ${t.hatalar && t.hatalar.length ? `<p class="score-notice">Not: ${t.hatalar.map((h) => escapeHtml(h.split(':')[0])).join(', ')} kaynağında bir sorun oldu, tarama diğer kaynaklarla devam etti.</p>` : ''}
    <div class="filters no-print">
      <div class="group" id="filtre-kaynak">
        <button class="f on" data-v="tumu">tümü</button>
        ${kaynaklar.map((k) => `<button class="f" data-v="${k}">${KAYNAK_ETIKET[k] || k}</button>`).join('')}
      </div>
      <div class="group" id="filtre-risk">
        <button class="f on" data-v="tumu">her risk</button>
        ${riskler.map((r) => `<button class="f" data-v="${r}">${RISK_ETIKET[r] || r}</button>`).join('')}
      </div>
    </div>
    <div id="timeline"></div>
    ${t.tovbe && t.tovbe.length ? `<a class="btn no-print" href="#/tovbe/${t.tarama_id}" style="display:inline-block;margin-top:1.5rem;">Tövbe önerilerini gör (${t.tovbe.length})</a>` : ''}
  `;

  function guvenliHref(url) {
    return /^https?:\/\//i.test(url || '') ? escapeHtml(url) : null;
  }

  function kayitHtml(k) {
    const href = guvenliHref(k.url);
    const baslik = href ? `<a href="${href}" target="_blank" rel="noopener">${escapeHtml(k.baslik)}</a>` : escapeHtml(k.baslik);
    const icerik = (k.icerik || '').slice(0, 220);
    return `
      <div class="entry" data-id="${k.id}">
        <div class="top"><span class="title">${baslik}</span><span class="date mono">${escapeHtml(k.tarih)}</span></div>
        <span class="src">${escapeHtml(KAYNAK_ETIKET[k.kaynak] || k.kaynak)}</span>
        ${k.eslesme === 'dusuk' ? `<p class="warn-note">⚠ Muhtemelen başka biri — aynı/benzer isimli başka bir kişiye ait olabilir.</p>` : ''}
        <p class="excerpt">${escapeHtml(icerik)}${(k.icerik || '').length > 220 ? '…' : ''}</p>
        ${k.gerekce ? `<p class="gerekce">${escapeHtml(k.gerekce)}</p>` : ''}
        <div class="tags">
          ${k.duygu ? `<span class="tag ${k.duygu === 'olumsuz' ? 'bad' : k.duygu === 'notr' ? 'warn' : 'good'}">${escapeHtml(DUYGU_ETIKET[k.duygu] || k.duygu)}</span>` : ''}
          ${k.dogruluk ? `<span class="tag ${k.dogruluk === 'yanlis' ? 'bad' : k.dogruluk === 'supheli' ? 'warn' : 'good'}">${escapeHtml(DOGRULUK_ETIKET[k.dogruluk] || k.dogruluk)}</span>` : ''}
          ${k.risk ? `<span class="tag ${k.risk === 'yok' ? 'good' : k.risk === 'eski_icerik' ? 'warn' : 'bad'}">${escapeHtml(RISK_ETIKET[k.risk] || k.risk)}</span>` : ''}
        </div>
        <button class="itiraz no-print ${k.itiraz_edildi ? 'on' : ''}">${k.itiraz_edildi ? '✓ Yanlış olarak işaretlendi' : 'Bu etiket yanlış'}</button>
      </div>`;
  }

  let gizliGoster = false;

  function draw() {
    const listelenen = t.kayitlar.filter((k) => (filtreKaynak === 'tumu' || k.kaynak === filtreKaynak) && (filtreRisk === 'tumu' || k.risk === filtreRisk));
    const gosterilen = listelenen.filter((k) => k.eslesme !== 'dusuk');
    const gizli = listelenen.filter((k) => k.eslesme === 'dusuk');
    const govde = gosterilen.length ? gosterilen.map(kayitHtml).join('') : (gizli.length ? '' : `<p class="empty">Bu filtreye uyan kayıt yok.</p>`);
    const gizliBlok = gizli.length
      ? `<button class="btn secondary small gizli-toggle no-print" style="margin-top:1rem;">${gizliGoster ? 'Benzer isimli hesapları gizle' : `${gizli.length} benzer isimli hesap gizlendi (göster)`}</button>${gizliGoster ? gizli.map(kayitHtml).join('') : ''}`
      : '';
    document.getElementById('timeline').innerHTML = govde + gizliBlok;
  }

  document.getElementById('filtre-kaynak').addEventListener('click', (e) => {
    const b = e.target.closest('button'); if (!b) return;
    filtreKaynak = b.dataset.v;
    document.querySelectorAll('#filtre-kaynak .f').forEach((x) => x.classList.toggle('on', x === b));
    draw();
  });
  document.getElementById('filtre-risk').addEventListener('click', (e) => {
    const b = e.target.closest('button'); if (!b) return;
    filtreRisk = b.dataset.v;
    document.querySelectorAll('#filtre-risk .f').forEach((x) => x.classList.toggle('on', x === b));
    draw();
  });

  document.querySelector('.yazdir').addEventListener('click', () => window.print());

  document.getElementById('timeline').addEventListener('click', async (e) => {
    if (e.target.classList.contains('gizli-toggle')) {
      gizliGoster = !gizliGoster;
      draw();
      return;
    }
    if (!e.target.classList.contains('itiraz')) return;
    const card = e.target.closest('.entry');
    const kayitId = card.dataset.id;
    const kayit = t.kayitlar.find((x) => String(x.id) === kayitId);
    const yeni = !kayit.itiraz_edildi;
    try {
      await api(`/kayit/${kayitId}`, { method: 'PATCH', body: { itiraz_edildi: yeni } });
      kayit.itiraz_edildi = yeni;
      e.target.classList.toggle('on', yeni);
      e.target.textContent = yeni ? '✓ Yanlış olarak işaretlendi' : 'Bu etiket yanlış';
    } catch (err) { toast(err.message); }
  });

  draw();
}

// ---------- Ekran 5: Tövbe ----------
async function renderTovbe(id) {
  app.innerHTML = `<div class="loading">Yükleniyor…</div>`;
  let t;
  try { t = await api(`/tarama/${id}`); } catch (e) { app.innerHTML = `<p class="error">${escapeHtml(e.message)}</p>`; return; }

  if (t.durum !== 'bitti') {
    app.innerHTML = `<p class="lede">Bu tarama henüz tamamlanmadı (${escapeHtml(t.durum)}).</p><a class="btn" href="#/ilerleme/${t.tarama_id}">İlerlemeyi gör</a>`;
    return;
  }

  const kayitById = {};
  t.kayitlar.forEach((k) => { kayitById[k.id] = k; });

  app.innerHTML = `
    <span class="eyebrow">Tövbe · Tarama #${t.tarama_id}</span>
    <h1 style="margin-top:.4rem;">Düzeltilebilecek kayıtlar.</h1>
    <p class="lede">Her öneri için hazır bir taslak var. Harekete geçtiğinde "Yapıldı" işaretle, uygun değilse "Yok say".</p>
    <div id="oneri-list" style="margin-top:1rem;"></div>
    <a class="btn secondary" href="#/defterim/${t.tarama_id}" style="display:inline-block;margin-top:1.5rem;">← Defterime dön</a>
  `;

  const list = document.getElementById('oneri-list');
  if (!t.tovbe.length) {
    list.innerHTML = `<p class="empty">Bu taramada tövbe önerisi gerektiren bir kayıt bulunmadı.</p>`;
    return;
  }

  function row(o) {
    const k = kayitById[o.kayit_id];
    return `
      <div class="oneri ${o.durum !== 'yapilacak' ? 'done' : ''}" data-id="${o.id}">
        <div class="head">
          <span class="aksiyon">${escapeHtml(AKSIYON_ETIKET[o.aksiyon] || o.aksiyon)}</span>
          <span class="ref">${k ? escapeHtml(k.baslik) : ''}</span>
        </div>
        <textarea readonly>${escapeHtml(o.taslak)}</textarea>
        <div class="actions">
          <button class="btn small kopyala" style="background:var(--accent);">Taslağı kopyala</button>
          <button class="f yapildi ${o.durum === 'yapildi' ? 'on' : ''}">Yapıldı</button>
          <button class="f yoksay ${o.durum === 'yoksay' ? 'on' : ''}">Yok say</button>
        </div>
      </div>`;
  }

  list.innerHTML = t.tovbe.map(row).join('');

  list.addEventListener('click', async (e) => {
    const card = e.target.closest('.oneri'); if (!card) return;
    const oneriId = card.dataset.id;
    const oneri = t.tovbe.find((x) => String(x.id) === oneriId);

    if (e.target.classList.contains('kopyala')) {
      await navigator.clipboard.writeText(card.querySelector('textarea').value);
      toast('Taslak kopyalandı.');
      return;
    }
    let yeniDurum = null;
    if (e.target.classList.contains('yapildi')) yeniDurum = e.target.classList.contains('on') ? 'yapilacak' : 'yapildi';
    if (e.target.classList.contains('yoksay')) yeniDurum = e.target.classList.contains('on') ? 'yapilacak' : 'yoksay';
    if (!yeniDurum) return;

    try {
      await api(`/tovbe/${oneriId}`, { method: 'PATCH', body: { durum: yeniDurum } });
      oneri.durum = yeniDurum;
      card.outerHTML = row(oneri);
    } catch (err) { toast(err.message); }
  });
}

function trendSvg(taramalar) {
  const noktalar = taramalar.filter((s) => s.risk_skoru != null).slice().reverse();
  if (noktalar.length < 2) return '';
  const w = 100, h = 32;
  const adim = w / (noktalar.length - 1);
  const pts = noktalar.map((s, i) => `${(i * adim).toFixed(1)},${(h - (s.risk_skoru / 100) * h).toFixed(1)}`).join(' ');
  return `
    <div class="trend">
      <span class="trend-label">Risk skoru trendi (${noktalar.length} tarama, soldan sağa zaman)</span>
      <svg viewBox="0 0 ${w} ${h}" preserveAspectRatio="none" class="trend-svg">
        <polyline points="${pts}" fill="none" stroke="var(--accent)" stroke-width="1.5" vector-effect="non-scaling-stroke"/>
      </svg>
    </div>`;
}

// ---------- Ekran 6: Geçmiş taramalar ----------
async function renderGecmis() {
  app.innerHTML = `<div class="loading">Yükleniyor…</div>`;
  let liste;
  try { liste = await api('/tarama'); } catch (e) { app.innerHTML = `<p class="error">${escapeHtml(e.message)}</p>`; return; }

  app.innerHTML = `
    <span class="eyebrow">Geçmiş</span>
    <h1 style="margin-top:.4rem;">Geçmiş taramalar.</h1>
    <p class="lede">İki tarama seç, aralarında neyin temizlendiğini gör.</p>
    ${trendSvg(liste)}
    <div id="scan-list" style="margin-top:1rem;"></div>
    <div class="compare-bar"><button class="btn" id="karsilastir-btn" disabled>Karşılaştır</button></div>
    <div id="compare-area"></div>
  `;

  if (!liste.length) {
    document.getElementById('scan-list').innerHTML = `<p class="empty">Henüz bir tarama yapmadın.</p>`;
    document.getElementById('karsilastir-btn').hidden = true;
    return;
  }

  document.getElementById('scan-list').innerHTML = liste.map((s) => `
    <label class="scan-row">
      <input type="checkbox" value="${s.tarama_id}">
      <span class="date mono">${new Date(s.tarih).toLocaleDateString('tr-TR')}</span>
      <span class="durum">${escapeHtml(s.durum)}</span>
      <span class="risk">${s.risk_skoru ?? '—'}</span>
    </label>
  `).join('');

  const checks = () => [...document.querySelectorAll('#scan-list input:checked')];
  document.getElementById('scan-list').addEventListener('change', () => {
    const c = checks();
    if (c.length > 2) c[0].checked = false;
    document.getElementById('karsilastir-btn').disabled = checks().length !== 2;
  });

  document.getElementById('karsilastir-btn').onclick = async () => {
    const [a, b] = checks().map((c) => c.value);
    await renderKarsilastirma(a, b);
  };
}

async function renderKarsilastirma(idA, idB) {
  const area = document.getElementById('compare-area');
  area.innerHTML = `<div class="loading">Karşılaştırılıyor…</div>`;
  const [ta, tb] = await Promise.all([api(`/tarama/${idA}`), api(`/tarama/${idB}`)]);
  const [eski, yeni] = new Date(ta.tarih) <= new Date(tb.tarih) ? [ta, tb] : [tb, ta];

  const anahtar = (k) => k.url || k.baslik;
  const eskiAnahtarlar = new Set(eski.kayitlar.map(anahtar));
  const yeniAnahtarlar = new Set(yeni.kayitlar.map(anahtar));
  const temizlenen = eski.kayitlar.filter((k) => !yeniAnahtarlar.has(anahtar(k)));
  const kalan = yeni.kayitlar.filter((k) => eskiAnahtarlar.has(anahtar(k)));
  const yeniCikan = yeni.kayitlar.filter((k) => !eskiAnahtarlar.has(anahtar(k)));

  area.innerHTML = `
    <div class="compare-grid">
      <div class="compare-col">
        <h3>Temizlendi (${temizlenen.length})</h3>
        ${temizlenen.map((k) => `<div class="compare-item cleaned">${escapeHtml(k.baslik)}</div>`).join('') || `<p class="empty">Yok</p>`}
      </div>
      <div class="compare-col">
        <h3>Yeni çıktı (${yeniCikan.length})</h3>
        ${yeniCikan.map((k) => `<div class="compare-item new">${escapeHtml(k.baslik)}</div>`).join('') || `<p class="empty">Yok</p>`}
      </div>
    </div>
    <div class="compare-col" style="margin-top:1px;">
      <h3>Hâlâ duruyor (${kalan.length})</h3>
      ${kalan.map((k) => `<div class="compare-item remains">${escapeHtml(k.baslik)}</div>`).join('') || `<p class="empty">Yok</p>`}
    </div>
  `;
}

// ---------- Ekran 7: Değerlendirme (sadece admin) ----------
function oranBari(etiket, oran, n) {
  const yuzde = oran == null ? 0 : Math.round(oran * 100);
  return `
    <div class="oran-satir">
      <span class="oran-etiket">${escapeHtml(etiket)} <span class="mono" style="color:var(--ink-faint);">(n=${n})</span></span>
      <div class="oran-bar"><span style="width:${yuzde}%;"></span></div>
      <span class="oran-deger mono">${oran == null ? '—' : yuzde + '%'}</span>
    </div>`;
}

async function renderDegerlendirme() {
  app.innerHTML = `<div class="loading">Yükleniyor…</div>`;
  let veri;
  try { veri = await api('/degerlendirme'); } catch (e) { app.innerHTML = `<p class="error">${escapeHtml(e.message)}</p>`; return; }

  const alanlar = Object.entries(veri.alanlar || {});
  app.innerHTML = `
    <span class="eyebrow">Değerlendirme</span>
    <h1 style="margin-top:.4rem;">LLM etiketleme doğruluğu.</h1>
    <p class="lede">Elle etiketlenmiş pilot küme ile karşılaştırma (degerlendirme_seti.json).</p>
    <div id="degerlendirme-alanlar" style="margin-top:1rem;"></div>
  `;

  const kutu = document.getElementById('degerlendirme-alanlar');
  if (!alanlar.length || alanlar.every(([, v]) => v.n === 0)) {
    kutu.innerHTML = `<p class="empty">Pilot küme henüz etiketlenmemiş (tüm değerler null) — doldurup tekrar bak.</p>`;
    return;
  }
  kutu.innerHTML = alanlar.map(([alan, v]) => `
    <div class="card" style="margin-bottom:1rem;">
      <h3 style="margin:0 0 .6rem;">${escapeHtml(alan)}</h3>
      ${oranBari('Genel doğruluk', v.dogruluk_orani, v.n)}
      ${Object.entries(v.siniflar).map(([sinif, m]) => `
        ${oranBari(sinif + ' · precision', m.precision, m.n)}
        ${oranBari(sinif + ' · recall', m.recall, m.n)}
      `).join('')}
    </div>
  `).join('');
}

// ---------- Router ----------
async function route() {
  clearInterval(activeTimer);
  const hash = location.hash.replace(/^#\/?/, '');
  const [screen, p1] = hash.split('/');

  if (!state.eposta && screen !== 'giris') {
    try { state.eposta = (await api('/ben')).eposta; }
    catch (_) { location.hash = '#/giris'; return; }
  }

  showTopbar(!!state.eposta && screen !== 'giris');
  setActiveNav(screen);

  if (screen === 'giris') return renderGiris();
  if (screen === 'ilerleme') return renderIlerleme(p1);
  if (screen === 'defterim') return renderDefterim(p1);
  if (screen === 'tovbe') return renderTovbe(p1);
  if (screen === 'gecmis') return renderGecmis();
  if (screen === 'degerlendirme') return renderDegerlendirme();
  return renderProfil();
}

document.getElementById('cikis-link').onclick = async (e) => {
  e.preventDefault();
  try { await api('/cikis', { method: 'POST' }); } catch (_) { /* cikis her halde yapilir */ }
  state.eposta = null;
  location.hash = '#/giris';
};

window.addEventListener('hashchange', route);
window.addEventListener('DOMContentLoaded', () => {
  if (!location.hash) location.hash = '#/profil';
  else route();
});
