'use strict'

const $ = selector => document.querySelector(selector)
const icons = {
  archive: 'M3 4h18v5H3zM5 9v11h14V9M10 13h4',
  restore: 'M4 10h10a6 6 0 0 1 0 12h-2M9 5l-5 5 5 5',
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
let tab = location.hash.startsWith('#archives/') ? 'archives' : 'all'
let ready = false
let feedUnavailable = false
const archiveKey = 't3-archives'
function readArchives() {
  const rows = [...read(archiveKey)].filter(row => row?.id && valid(row.offer?.url) && typeof row.offer.source === 'string')
  return new Map(rows.map(row => [row.offer.url,row]))
}
let archived = readArchives()
let noticeTimer

function notify(message, undo) {
  const notice = $('#notice')
  notice.replaceChildren(message)
  if (undo) notice.append(button('','Annuler',undo,'Annuler'))
  notice.hidden = false
  clearTimeout(noticeTimer)
  noticeTimer = setTimeout(() => { notice.hidden = true }, 6500)
}

function setArchived(d, removing, undo=false) {
  const next = readArchives()
  for (const offer of d.offers) {
    if (removing) next.delete(offer.url)
    else next.set(offer.url,{id:d.id,offer})
  }
  try {
    localStorage.setItem(archiveKey,JSON.stringify([...next.values()]))
  } catch {
    notify('Impossible de modifier les archives. Vérifiez le stockage du navigateur.')
    return
  }
  archived = next
  render()
  const n = d.offers.length
  const message = n === 1 ? 'Annonce '+(removing ? 'restaurée' : 'archivée')
    : n+' annonces '+(removing ? 'restaurées' : 'archivées')
  notify(undo ? 'Action annulée' : message,undo ? null : () => setArchived(d,!removing,true))
}

function visibleHomes() {
  if (tab === 'archives') {
    return groupPublications([...archived.values()].map(({id,offer}) => ({id,offers:[offer]})))
      .map(normalize).filter(Boolean)
  }
  return listings.filter(d => tab !== 'saved' || saved.has(d.id)).map(d =>
    normalize({id:d.id,offers:d.offers.filter(o => !archived.has(o.url))})).filter(Boolean)
}

function priority(source) {
  if (['Century 21','Lamy','l’Adresse'].includes(source)) return 0
  if (source.startsWith('Century 21 ')) return 1
  if (['in’li','CDC Habitat','Citya','Laforêt','Nestenn','Square Habitat','Crédit Agricole Immobilier'].includes(source)) return 2
  return 3
}
function normalize(group) {
  const offers = group.offers.filter(o => valid(o.url)).map(o => ({...o,source:agencyName(o)}))
    .sort((a,b) => priority(a.source)-priority(b.source))
  if (!offers.length) return null
  const best = offers[0]
  // Favoris enregistrés pendant la version qui affichait une carte par URL.
  for (const offer of offers) {
    if (saved.delete(offer.url) || saved.delete(group.id+'-'+encodeURIComponent(offer.url))) saved.add(group.id)
  }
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
    () => large ? node.classList.toggle('full') : inspect(d,index),image)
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
  $('#count').textContent = listings.filter(d => saved.has(d.id) && d.offers.some(o => !archived.has(o.url))).length
  $('#archiveCount').textContent = new Set([...archived.values()].map(row => row.id)).size
}
function groupHash(id) {
  return (tab === 'archives' ? '#archives/' : '#groupe/')+encodeURIComponent(id)
}
function inspect(d,index=0) {
  if (d.offers.length === 1) return details(d,index)
  history.pushState({fromGrid:true},'', groupHash(d.id))
  render()
  window.scrollTo(0,0)
  $('#groupIntro h1').focus()
}
function card(d,inside=false) {
  const media = gallery(d)
  const fav = button('circle heart','Favori à ' + d.town,() => {
    if (saved.has(d.id)) saved.delete(d.id)
    else saved.add(d.id)
    persist('t3-saved',saved)
    fav.setAttribute('aria-pressed', String(saved.has(d.id)))
    if (tab === 'saved' || $('#individual').checked) render()
    else count()
  },icon('heart'))
  fav.setAttribute('aria-pressed',String(saved.has(d.id)))
  const name = formatSource(d.source)
  const badge = d.offers.length === 1 ? el('span','source',name) :
    button('source',name+' · Voir les '+d.offers.length+' annonces',
      () => inspect(d),
      name+' · '+d.offers.length+' annonces',icon('down'))
  media.append(badge)
  if (!inside && tab !== 'archives') media.append(fav)
  const place = button('place', 'Détails à ' + d.town, () => inspect(d),d.town)
  if (d.district || d.postal) place.append(el('span','',d.district || d.postal))
  const actions = d.offers.length > 1
    ? el('div','actions',button('cta','Comparer les annonces à '+d.town,()=>inspect(d),
        icon('folder'),'Voir les '+d.offers.length+' annonces',icon('next')))
    : el('div','actions',
        button('link','Conditions et pièces à fournir pour ' + d.town,()=>details(d,0,true),icon('doc'),'Conditions & pièces'),
        link(priority(d.source) === 0 ? 'Voir chez '+name : 'Voir l’annonce',d.url))
  const checks = []
  if (new Set(d.offers.map(o=>o.rent).filter(v=>v!=null)).size>1) checks.push('Loyers différents selon la source')
  if (!d.rooms) checks.push('Nombre de pièces à vérifier')
  if (d.lease) checks.push(d.lease)
  if (d.available) checks.push(d.available)
  const areas = [...new Set(d.offers.map(o=>o.area).filter(Boolean))].sort((a,b)=>a-b)
  if (areas.length>1) checks.push('Surfaces publiées de '+format.format(areas[0])+' à '+format.format(areas.at(-1))+' m²')
  const note = checks.length ? [el('p','caution',checks.join(' · '))] : []
  const restoring = tab === 'archives'
  const label = (restoring ? 'Restaurer' : 'Archiver') + (d.offers.length > 1 ? ' les '+d.offers.length+' annonces' : '')
  const archive = button('archiveAction',label+' · '+d.town+' · '+name,()=>setArchived(d,restoring),
    icon(restoring ? 'restore' : 'archive'),label)
  const tile = el('article','card',media,el('div','info',price(d),place,specs(d),...note,actions,archive))
  if (d.offers.length > 1) {
    tile.classList.add('grouped')
    tile.onclick = e => { if (!e.target.closest('button,a')) inspect(d) }
  }
  return tile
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
  if (d.hc != null && d.charges != null && d.cc != null && d.cc !== d.hc+d.charges+(d.parkingCC||0)) {
    features.push('Le détail des charges ne correspond pas au total publié. Montant à vérifier.')
  }
  const costs = []
  for (const [key,label] of [['hc','Loyer hors charges'],['charges','Charges'],['parkingCC','Stationnement déjà inclus'],
     ['mandatory','Suppléments inclus dans le total'],['deposit','Dépôt de garantie'],['fees','Honoraires']]) {
    if (d[key] == null || (key==='mandatory' && !d[key])) continue
    costs.push(el('li','',label+' · '+money(d[key])))
  }
  if (features.length) panel.append(el('p','meta',features.join(' · ')))
  const breakdown = costs.length ? [section('Détail du prix',el('ul','',...costs))] : []
  if (!application) panel.append(...breakdown)
  const conditions = section('Conditions de candidature')
  const documents = section('Pièces à fournir')
  const {pieces,...facts} = d.conditions || {}
  if (Object.values(facts).length) conditions.append(el('p','',[...new Set(Object.values(facts))].join(' · ')))
  if (pieces) documents.append(el('p','',pieces))
  if (conditions.childElementCount===1) conditions.append(el('p','','Aucune condition relevée. Vérifiez les revenus, le contrat et les garanties demandés auprès du bailleur.'))
  if (documents.childElementCount===1) documents.append(el('p','','La liste exacte des pièces reste à confirmer auprès du bailleur.'))
  if (d.source==='in’li') {
    conditions.append(el('p','','En général, in’li demande un compte candidat et des revenus d’au moins trois fois le loyer. Des plafonds de ressources peuvent s’appliquer selon le dispositif. À confirmer pour cette offre.'))
    documents.append(el('p','','Pour un salarié, in’li indique notamment les trois derniers bulletins de salaire, le contrat ou une attestation employeur, les trois dernières quittances ou une attestation d’hébergement et l’avis d’imposition N−2.'),
      link('Guide de candidature in’li',inliGuide,'guide'))
  } else {
    documents.append(el('p','','Vous pouvez préparer une pièce d’identité, vos justificatifs de domicile, d’activité et de revenus et votre avis d’imposition.'),
      link('Liste de référence sur DossierFacile',guide,'guide'))
  }
  panel.append(conditions,documents,
    section('Annonce originale',el('div','sources',link(formatSource(d.source),d.url))),
    el('p','meta note','Dernière observation le '+when(d.seen)+'. Disponibilité à vérifier.'))
  if (application) {
    panel.append(...breakdown)
    show(panel)
  } else show(gallery(d,true,index),panel)
}
function empty(heading,description,label,action) {
  grid.replaceChildren(el('div','empty',el('h2','',heading),el('p','',description),button('cta',label,action,label)))
}
function leaveGroup() {
  if (history.state?.fromGrid) return history.back()
  history.replaceState(null,'',location.pathname+location.search)
  render()
}
function render() {
  if (!ready) return
  count()
  for (const name of ['all','saved','archives']) $('#'+name).setAttribute('aria-pressed',String(tab===name))
  if (feedUnavailable && tab !== 'archives') {
    $('.intro').hidden = false
    $('#groupIntro').hidden = true
    $('#archiveNote').hidden = true
    $('#heading').textContent = tab === 'saved' ? 'Mes favoris' : 'Appartements T3'
    $('#result').textContent = 'Indisponible'
    empty('Chargement impossible','Les annonces sont momentanément indisponibles.','Réessayer',load)
    return
  }
  const homes = visibleHomes()
  const group = homes.find(d => location.hash === groupHash(d.id))
  if (!group && /^#(groupe|archives)\//.test(location.hash)) history.replaceState(null,'',location.pathname+location.search)
  $('.intro').hidden = !!group
  const intro = $('#groupIntro')
  intro.hidden = !group
  if (group) {
    const heading = el('h1','',group.town+' · '+group.offers.length+' annonce'+(group.offers.length>1?'s':''))
    heading.tabIndex = -1
    intro.replaceChildren(button('link','Retour aux résultats',leaveGroup,icon('prev'),'Retour aux résultats'),
      heading,el('p','meta',tab === 'archives' ? 'Restaurez chaque publication séparément ou revenez aux archives pour restaurer le groupe.' :
        'Chaque bouton Archiver concerne uniquement la publication de ce site.'))
    grid.replaceChildren(...group.offers.map(offer => card(normalize({id:group.id,offers:[offer]}),true)))
    return
  }
  $('#heading').textContent = {saved:'Mes favoris',archives:'Mes archives',all:'Appartements T3'}[tab]
  $('#archiveNote').hidden = tab !== 'archives'
  const town = $('#town').value
  const selection = homes.flatMap(d =>
    $('#individual').checked ? d.offers.map(offer => normalize({id:d.id,offers:[offer]})) : [d])
  for (const option of $('#town').options) {
    if (!option.value) continue
    const total = selection.filter(x => x.offers.some(o => o.town === option.value)).length
    option.textContent = option.value + ' (' + total + ')'
  }
  const rows = selection.filter(x => !town || x.offers.some(o => o.town === town))
  const sort = $('#sort').value
  const rank = d => {
    if (sort==='size') return -(d.area??0)
    if (sort==='date') return -Date.parse(d.seen)
    return d.rent == null ? Infinity : sort==='high' ? -d.rent : d.rent
  }
  rows.sort((a,b) => rank(a)-rank(b) || a.town.localeCompare(b.town,'fr'))
  const total = rows.reduce((sum,d) => sum+d.offers.length,0)
  $('#result').textContent = total + ' annonce'+(total===1?'':'s') +
    (total > rows.length ? ' sur '+rows.length+' fiche'+(rows.length===1?'':'s') : '')
  grid.replaceChildren(...rows.map(row => card(row)))
  if (!rows.length) {
    if (town) empty((tab==='saved' ? 'Aucun favori à ' : tab==='archives' ? 'Aucune archive à ' : 'Aucune annonce retenue à ')+town,
      'Sélectionnez une autre commune pour élargir la recherche.',
      'Toutes les villes',()=>{$('#town').value='';render()})
    else if (tab==='archives') empty('Aucune annonce archivée','Utilisez Archiver sur une fiche pour la retrouver ici.','Voir les annonces',()=>switchTab('all'))
    else if (tab==='saved') empty('Aucun favori','Touchez le cœur sur une annonce pour la retrouver ici.','Voir les annonces',()=>switchTab('all'))
    else if (archived.size) empty('Aucune annonce à afficher','Les annonces archivées restent consultables.','Voir les archives',()=>switchTab('archives'))
    else empty('Aucune annonce pour le moment','Revenez après la prochaine collecte.','Actualiser',load)
  }
}
function switchTab(name) {
  if (location.hash) history.replaceState(null,'',location.pathname+location.search)
  tab = name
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
    const groups = groupPublications(feed.listings)
    listings = groups.map(normalize).filter(Boolean)
    persist('t3-saved',saved)
    $('#date').textContent = 'Dernière collecte le '+when(feed.updated_at)
    feedUnavailable = false
  } catch {
    feedUnavailable = true
  }
  ready = true
  grid.setAttribute('aria-busy','false')
  render()
}
$('#individual').onchange = $('#town').onchange = $('#sort').onchange = render
window.addEventListener('popstate',() => {
  if (location.hash.startsWith('#archives/')) tab = 'archives'
  if (location.hash.startsWith('#groupe/') && tab === 'archives') tab = 'all'
  render()
})
window.addEventListener('storage',e => {
  if (e.key === archiveKey || e.key === null) {
    archived = readArchives()
    render()
  }
})
for (const name of ['all','saved','archives']) $('#'+name).onclick = () => switchTab(name)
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
      const read = s.coverage?.read ?? s.read
      const state = read ? `${read} fiche${read > 1 ? 's' : ''}${s.partial ? ' · partiel' : ''}` : statusNames[s.status] || 'À vérifier'
      const row = el('details','sourceRow',el('summary','',s.name,el('small',s.read ? 'read' : '',state)))
      if (s.coverage) {
        const towns = Object.entries(s.coverage.towns).map(([town,n]) => town+' ('+n+')')
        row.append(el('p','note',read+' fiches distinctes lues sur '+s.coverage.links+' liens. '+
          'Communes ciblées retrouvées sur les fiches, toutes tailles confondues — '+(towns.join(', ') || 'aucune')+'.'))
      }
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
