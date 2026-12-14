'use strict'

const $ = selector => document.querySelector(selector)
const icons = {
  heart: 'M20.5 4.9a5.6 5.6 0 0 0-7.9 0l-.6.7-.7-.7a5.6 5.6 0 0 0-7.9 7.9L12 21l8.5-8.2a5.6 5.6 0 0 0 0-7.9Z',
  folder: 'M3 19V5a1 1 0 0 1 1-1h5l2 3h9a1 1 0 0 1 1 1v11a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1ZM3 10h18',
  pin: 'M20 10c0 6-8 12-8 12S4 16 4 10a8 8 0 1 1 16 0ZM15 10a3 3 0 1 0-6 0 3 3 0 1 0 6 0',
  map: 'M3 21V5l6-3 6 3 6-3v16l-6 3-6-3-6 3ZM9 2v16M15 5v16',
  down: 'm6 9 6 6 6-6',
  sort: 'M8 20V4m-4 4 4-4 4 4m4-4v16m-4-4 4 4 4-4',
  close: 'M6 6l12 12M6 18 18 6',
  prev: 'm15 6-6 6 6 6',
  next: 'm9 6 6 6-6 6',
  expand: 'M3 9V3h6m6 0h6v6M3 15v6h6m6 0h6v-6M3 3l6 6m6 6 6 6',
  bed: 'M3 19v-5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2v5M3 17h18M5 12V6a1 1 0 0 1 1-1h12a1 1 0 0 1 1 1v6M7 12V9h4v3m2 0V9h4v3',
  sofa: 'M5 10V7a3 3 0 0 1 3-3h8a3 3 0 0 1 3 3v3M5 19v2m14-2v2M6 14v-2a2 2 0 0 0-4 0v4a3 3 0 0 0 3 3h14a3 3 0 0 0 3-3v-4a2 2 0 0 0-4 0v2Z',
  parking: 'M5 3h14q2 0 2 2v14q0 2-2 2H5q-2 0-2-2V5q0-2 2-2ZM10 17V7h3a3 3 0 0 1 0 6h-3',
  level: 'M3 19h6v-5h6V9h6V4M3 5h6m0 0v6M9 5l-6 6',
  doc: 'M6 2h8l5 5v15H5V2ZM14 2v6h5M9 12h6m-6 4h6',
  external: 'M5 19 19 5M6 5h13v13',
  house: 'M2 11 12 3l10 8M5 9v12h14V9M10 21v-7h4v7'
}
function el(tag, cls, ...children) {
  const node = document.createElement(tag)
  if (cls) node.className = cls
  node.append(...children)
  return node
}
function icon(name) {
  const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg')
  const path = document.createElementNS(svg.namespaceURI, 'path')
  path.setAttribute('d', icons[name])
  svg.append(path)
  for (const [k,v] of Object.entries({ viewBox:'0 0 24 24', fill:'none', stroke:'currentColor',
      'stroke-linecap':'round','stroke-linejoin':'round','aria-hidden':'true' })) svg.setAttribute(k, v)
  return svg
}
document.querySelectorAll('[data-icon]').forEach(n => n.append(icon(n.dataset.icon)))

function button(cls, label, action, ...children) {
  const b = el('button', cls, ...children)
  b.setAttribute('aria-label', label)
  b.onclick = action
  return b
}
function valid(value) {
  try {
    const url = new URL(value)
    return url.protocol === 'https:' && !url.username && !url.password
  } catch { return false }
}
function link(label, url, cls='cta') {
  const a = el('a', cls, label, icon('external'))
  a.href = url
  a.target = '_blank'
  a.rel = 'noopener noreferrer'
  a.setAttribute('aria-label', label + ' (nouvel onglet)')
  return a
}
function read(key) {
  try { return new Set(JSON.parse(localStorage.getItem(key) || '[]')) }
  catch { return new Set() }
}
function persist(key, values) {
  try { localStorage.setItem(key, JSON.stringify([...values])) } catch { /* Session seulement */ }
}
const saved = read('t3-saved')
const prepared = read('t3-documents')
const modal = $('#modal')
const grid = $('#grid')
const format = new Intl.NumberFormat('fr-FR', {maximumFractionDigits:2})
const money = n => format.format(n / 100) + ' €'
const when = t => new Intl.DateTimeFormat('fr-FR', {dateStyle:'long', timeStyle:'short', timeZone:'Europe/Paris'}).format(new Date(t))
const formatSource = s => s.replace("Bien'ici", 'Bien’ici')
const guide = 'https://aide.dossierfacile.logement.gouv.fr/fr/article/liste-des-documents-a-fournir-scnv25/'
const inliGuide = 'https://www.inli.fr/___aide-conseils'
let listings = []
let onlySaved = false
let ready = false

function normalize(group) {
  const offers = group.offers.filter(o => valid(o.url))
  if (!offers.length) return null
  const best = offers[0]
  const photos = [...new Set(offers.flatMap(o => o.photos?.length ? o.photos : [o.photo]).filter(valid))]
  const item = { ...best, id: group.id, offers, photos, town: best.town || best.postal || 'Ville à vérifier' }
  for (const key of ['area','beds','rooms','district','furnished','floor','parking']) {
    item[key] ??= offers.find(o => o[key] != null)?.[key]
  }
  if (item.floor) item.floor = String(item.floor).replace(/^(\d+) étage$/, (_,n) => n + (n==='1'?'er':'e') + ' étage')
  return item
}
function price(d) {
  if (d.rent == null) {
    const known = d.hc ?? d.published
    return el('p','price', known == null ? 'Prix à vérifier' : money(known),
      el('small','',d.hc != null ? 'hors charges' : 'charges à vérifier'))
  }
  return el('p','price', money(d.rent), el('small','','/ mois CC'))
}
function specs(d) {
  const parts = []
  parts.push(['expand',d.area > 0 ? format.format(d.area) + ' m²' : 'Surface à vérifier'])
  if (d.beds) parts.push(['bed',d.beds + (d.beds > 1 ? ' chambres' : ' chambre')])
  else parts.push(['bed','Chambres à vérifier'])
  if (d.furnished && /^meublé$/i.test(d.furnished)) parts.push(['sofa','Meublé'])
  else if (d.parking?.startsWith('inclus')) parts.push(['parking','Parking'])
  else if (d.floor) parts.push(['level', d.floor])
  else if (d.rooms) parts.push(['house', d.rooms + ' pièces'])
  return el('div','specs', ...parts.map(([name,value]) => el('span','',icon(name),value)))
}
function gallery(d, large=false, start=0) {
  const node = el('div', large ? 'media dialogPhoto' : 'media')
  const photos = [...d.photos]
  let index = start
  let swipe
  const image = el('img','photo')
  image.referrerPolicy = 'no-referrer'
  image.decoding = 'async'
  const open = button('open',large ? 'Agrandir ou réduire la photo' : 'Voir le logement à ' + d.town,
    () => large ? node.classList.toggle('full') : details(d,index),image)
  const dots = el('div','dots')
  const prev = button('circle prev','Photo précédente', () => move(-1),icon('prev'))
  const next = button('circle next','Photo suivante', () => move(1),icon('next'))
  function move(delta) {
    if (!photos.length) {
      open.replaceChildren(el('span','missing',icon('house'),'Photo indisponible'))
      dots.remove();prev.remove();next.remove()
      return
    }
    index = (index + delta + photos.length) % photos.length
    image.alt = 'Appartement à ' + d.town + ', photo ' + (index + 1)
    image.src = photos[index]
    for (const btn of [prev,next]) btn.hidden = photos.length < 2
    dots.replaceChildren(...(photos.length < 2 ? [] : photos.map((_,i) => el('i',i===index?'selected':''))))
  }
  image.onerror = () => {
    const failed = photos.splice(index,1)[0]
    d.photos = d.photos.filter(url => url !== failed)
    move(0)
  }
  node.addEventListener('touchstart',e => {swipe=e.touches[0].clientX}, {passive:true})
  node.addEventListener('touchend', e => {
    const distance = swipe-e.changedTouches[0].clientX
    if (Math.abs(distance)>45 && photos.length>1) move(Math.sign(distance))
  },{passive:true})
  node.append(open,prev,next,dots)
  move(0)
  return node
}
function count() {
  $('#count').textContent = listings.filter(d => saved.has(d.id)).length
}
function card(d) {
  const media = gallery(d)
  const fav = button('circle heart','Favori à ' + d.town,() => {
    if (saved.has(d.id)) saved.delete(d.id)
    else saved.add(d.id)
    persist('t3-saved',saved)
    fav.setAttribute('aria-pressed', String(saved.has(d.id)))
    if (onlySaved) render()
    else count()
  },icon('heart'))
  fav.setAttribute('aria-pressed',String(saved.has(d.id)))
  media.append(el('span','source',formatSource(d.source) + (d.offers.length>1 ? ' +'+(d.offers.length-1) : '')),fav)
  const place = button('place', 'Détails à ' + d.town, () => details(d),d.town)
  if (d.district || d.postal) place.append(el('span','',d.district || d.postal))
  const actions = el('div','actions',
    button('link','Conditions et pièces à fournir pour ' + d.town,()=>details(d,0,true),icon('doc'),'Conditions & pièces'),
    link('Voir l’annonce',d.url))
  const checks = []
  if (!d.rooms) checks.push('Nombre de pièces à vérifier')
  if (d.lease) checks.push(d.lease)
  if (d.available) checks.push(d.available)
  if (new Set(d.offers.map(o=>o.area).filter(Boolean)).size>1) checks.push('Surface à vérifier selon la source')
  const note = checks.length ? [el('p','caution',checks.join(' · '))] : []
  return el('article','card',media,el('div','info',price(d),place,specs(d),...note,actions))
}
function section(title,...parts) {
  return el('section','',el('h3','',title),...parts)
}
function show(...content) {
  $('#body').replaceChildren(...content)
  modal.showModal()
  $('#body').scrollTop = 0
}
function title(value) {
  const node = el('h2','',value)
  node.id = 'modal-title'
  return node
}
const standard = ['Pièce d’identité','Justificatif de domicile','Justificatif de situation professionnelle',
  'Justificatifs de ressources','Avis d’imposition','Justificatifs du garant, le cas échéant']
function checklist() {
  const box = section('Pièces à préparer')
  for (const [i,name] of standard.entries()) {
    const check = el('input')
    check.type = 'checkbox'
    check.checked = prepared.has(i)
    check.onchange = () => {
      if (check.checked) prepared.add(i)
      else prepared.delete(i)
      persist('t3-documents',prepared)
    }
    box.append(el('label','',check,name))
  }
  show(el('div','panel',title('Mon dossier'),
    el('p','meta','Liste indicative pour une location. Chaque bailleur précise ses demandes.'),
    box,link('Consulter DossierFacile',guide,'guide'),
    el('section','',el('p','note','Les cases cochées restent sur cet appareil. Aucun document à envoyer ici.'))))
}
function details(d, index=0, application=false) {
  const panel = el('div','panel',title([d.town,d.district].filter(Boolean).join(' · ')),price(d),specs(d))
  const features = [d.floor,d.parking && 'Parking '+d.parking,d.lease,d.available].filter(Boolean)
  if (d.source === 'LocService' && d.published != null && d.cc != null && d.published !== d.cc) {
    features.push('LocService affiche '+money(d.published)+' en tête de fiche et '+money(d.cc)+' CC dans la description. Montant à confirmer.')
  }
  if (!d.rooms) features.push('Nombre de pièces à vérifier')
  if (new Set(d.offers.map(o=>o.area).filter(Boolean)).size>1) {
    features.push('Surfaces divergentes — '+d.offers.filter(o=>o.area).map(o=>formatSource(o.source)+' '+format.format(o.area)+' m²').join(', '))
  }
  if (d.hc != null && d.charges != null && d.cc != null && d.cc !== d.hc+d.charges+(d.parkingCC||0)) {
    features.push('Le détail des charges ne correspond pas au total publié. Montant à vérifier.')
  }
  const costs = []
  for (const [key,label] of [['hc','Loyer hors charges'],['charges','Charges'],['parkingCC','Stationnement déjà inclus'],
     ['mandatory','Suppléments inclus dans le total'],['deposit','Dépôt de garantie'],['fees','Honoraires']]) {
    const offer = d.offers.find(o => o[key] != null)
    if (!offer || (key==='mandatory' && !offer[key])) continue
    costs.push(el('li','',label+' · '+money(offer[key])+(d.offers.length>1 ? ' ('+formatSource(offer.source)+')':'')))
  }
  if (features.length) panel.append(el('p','meta',features.join(' · ')))
  const breakdown = costs.length ? [section('Détail du prix',el('ul','',...costs))] : []
  if (!application) panel.append(...breakdown)
  const conditions = section('Conditions de candidature')
  const documents = section('Pièces à fournir')
  for (const o of d.offers) {
    const {pieces,...facts} = o.conditions || {}
    const prefix = d.offers.length>1 ? formatSource(o.source)+' — ' : ''
    if (Object.values(facts).length) conditions.append(el('p','',prefix + [...new Set(Object.values(facts))].join(' · ')))
    if (pieces) documents.append(el('p','',prefix+pieces))
  }
  if (conditions.childElementCount===1) conditions.append(el('p','','Aucune condition relevée. Vérifiez les revenus, le contrat et les garanties demandés auprès du bailleur.'))
  if (documents.childElementCount===1) documents.append(el('p','','La liste exacte des pièces reste à confirmer auprès du bailleur.'))
  if (d.offers.some(o=>o.source==='in’li')) {
    conditions.append(el('p','','En général, in’li demande un compte candidat et des revenus d’au moins trois fois le loyer. Des plafonds de ressources peuvent s’appliquer selon le dispositif. À confirmer pour cette offre.'))
    documents.append(el('p','','Pour un salarié, in’li indique notamment les trois derniers bulletins de salaire, le contrat ou une attestation employeur, les trois dernières quittances ou une attestation d’hébergement et l’avis d’imposition N−2.'),
      link('Guide de candidature in’li',inliGuide,'guide'))
  } else {
    documents.append(el('p','','Vous pouvez préparer une pièce d’identité, vos justificatifs de domicile, d’activité et de revenus et votre avis d’imposition.'),
      link('Liste de référence sur DossierFacile',guide,'guide'))
  }
  panel.append(conditions,documents,
    section(d.offers.length===1 ? 'Annonce originale' : 'Annonces originales',
      el('div','sources',...d.offers.map(o => link(formatSource(o.source)+(d.offers.length>1 && o.rent!=null ? ' · '+money(o.rent):''),o.url)))),
    el('p','meta note','Dernière observation le '+when(d.seen)+'. Disponibilité à vérifier.'))
  if (application) {
    panel.append(...breakdown)
    show(panel)
  } else show(gallery(d,true,index),panel)
}
function empty(heading,description,label,action) {
  grid.replaceChildren(el('div','empty',el('h2','',heading),el('p','',description),button('cta',label,action,label)))
}
function render() {
  if (!ready) return
  count()
  $('#all').setAttribute('aria-pressed',String(!onlySaved))
  $('#saved').setAttribute('aria-pressed',String(onlySaved))
  $('#heading').textContent = onlySaved ? 'Mes favoris' : 'Appartements T3'
  const town = $('#town').value
  const selection = listings.filter(x => !onlySaved || saved.has(x.id))
  for (const option of $('#town').options) {
    if (!option.value) continue
    const total = selection.filter(x => x.town === option.value).length
    option.textContent = option.value + ' (' + total + ')'
  }
  const rows = selection.filter(x => !town || town===x.town)
  const sort = $('#sort').value
  const rank = d => {
    if (sort==='size') return -(d.area??0)
    if (sort==='date') return -Date.parse(d.seen)
    return d.rent == null ? Infinity : sort==='high' ? -d.rent : d.rent
  }
  rows.sort((a,b) => rank(a)-rank(b) || a.town.localeCompare(b.town,'fr'))
  $('#result').textContent = rows.length + ' annonce'+(rows.length===1?'':'s')
  grid.replaceChildren(...rows.map(card))
  if (!rows.length) {
    if (town) empty(onlySaved ? 'Aucun favori à '+town : 'Aucune annonce retenue à '+town,
      onlySaved ? 'Vous pouvez enregistrer un logement en touchant le cœur.' :
        'Aucune fiche consultée dans cette commune ne correspond aux critères actuels. La recherche ne couvre encore qu’une partie des offres.',
      'Toutes les villes',()=>{$('#town').value='';render()})
    else if (onlySaved) empty('Aucun favori','Touchez le cœur sur une annonce pour la retrouver ici.','Voir les annonces',()=>switchTab(false))
    else empty('Aucune annonce pour le moment','Revenez après la prochaine collecte.','Actualiser',load)
  }
}
function switchTab(favorites) {
  onlySaved = favorites
  $('#town').value = ''
  render()
}
async function load() {
  ready = false
  grid.setAttribute('aria-busy','true')
  $('#result').textContent = 'Chargement…'
  try {
    const response = await fetch('/api/listings',{signal:AbortSignal.timeout(12000)})
    if (!response.ok) throw new Error()
    const feed = await response.json()
    listings = feed.listings.map(normalize).filter(Boolean)
    $('#date').textContent = 'Dernière collecte le '+when(feed.updated_at)
    ready = true
    render()
  } catch {
    $('#result').textContent = 'Indisponible'
    empty('Chargement impossible','Les annonces sont momentanément indisponibles.','Réessayer',load)
  } finally { grid.setAttribute('aria-busy','false') }
}
$('#town').onchange = $('#sort').onchange = render
$('#all').onclick = () => switchTab(false)
$('#saved').onclick = () => switchTab(true)
const statusNames = {
  vide_confirme: 'Recherche vide', acces_bloque: 'Accès bloqué',
  manuel: 'Consultation manuelle', compte_requis: 'Compte requis',
  indisponible: 'Indisponible', erreur: 'À vérifier', javascript_requis: 'Rendu incomplet'
}
async function directory() {
  const panel = el('div','panel directory',title('Les 59 sources'))
  const info = el('p','note','Chargement du bilan…')
  panel.append(info)
  show(panel)
  try {
    const response = await fetch('/sources.json',{signal:AbortSignal.timeout(12000)})
    if (!response.ok) throw new Error()
    const {date, sources} = await response.json()
    const day = new Intl.DateTimeFormat('fr-FR',{dateStyle:'long'}).format(new Date(date + 'T12:00:00'))
    const count = sources.filter(s => s.read > 0).length
    info.textContent = `Bilan des essais locaux au ${day}. ${count} sites ont fourni des fiches, doublons et biens hors critères compris. Un accès bloqué ne dit rien sur les disponibilités.`
    const input = el('input')
    input.type = 'search'
    input.placeholder = 'Rechercher un site'
    input.setAttribute('aria-label',input.placeholder)
    const normalize = s => s.toLowerCase().normalize('NFD').replace(/[^a-z0-9]/g,'')
    const rows = sources.map(s => {
      const state = s.read ? `${s.read} fiche${s.read > 1 ? 's' : ''}${s.partial ? ' · partiel' : ''}` : statusNames[s.status] || 'À vérifier'
      const row = el('details','sourceRow',el('summary','',s.name,el('small',s.read ? 'read' : '',state)))
      if (s.status === 'acces_bloque' && s.browser && s.browserAttempts != null) {
        row.append(el('p','note',s.browserAttempts
          ? s.browser + ' a tenté d’ouvrir la recherche. Le site a refusé la consultation automatique.'
          : s.browser + ' a dû s’arrêter avant la recherche, lors de la lecture des règles d’accès du site.'))
      }
      if (s.reason) row.append(el('p','note',s.reason))
      if (s.terms && valid(s.terms)) row.append(link('Conditions du site',s.terms,'guide'))
      for (const search of s.searches) {
        if (valid(search.url)) row.append(link(search.label,search.url,'guide'))
      }
      return row
    })
    const empty = el('p','note','Aucun site trouvé.')
    empty.hidden = true
    input.oninput = () => {
      const q = normalize(input.value)
      rows.forEach((row,i) => { row.hidden = !normalize(sources[i].name).includes(q) })
      empty.hidden = rows.some(row => !row.hidden)
    }
    panel.append(input,empty,...rows)
  } catch {
    info.textContent = 'Bilan indisponible. Fermez puis rouvrez la liste pour réessayer.'
  }
}
$('#coverage').onclick = directory
$('#folder').onclick = checklist
$('.close').onclick = () => modal.close()
modal.onclick = e => { if (e.target===modal) modal.close() }
modal.onkeydown = e => {
  if (e.key==='ArrowRight') modal.querySelector('.next')?.click()
  if (e.key==='ArrowLeft') modal.querySelector('.prev')?.click()
}
load()
