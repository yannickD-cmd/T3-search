'use strict'

// L'historique établit l'identité du logement. Une divergence de prix ou
// de surface est affichée sur la fiche, sans retirer le lien du dossier.
function groupPublications(candidates) {
  const homes = new Map()
  for (const {id,offers} of candidates) {
    if (!homes.has(id)) homes.set(id,{id,offers:[]})
    homes.get(id).offers.push(...offers)
  }
  return [...homes.values()]
}

function agencyName(offer) {
  if (offer.source !== 'Century 21') return offer.source
  const branches = {
    'www.century21eureka.com':'Eureka · Fresnes',
    'www.century21-les-arcades-cachan.com':'Les Arcades · Cachan',
    'www.century21kbimmobiliervillejuif.com':'K.B. Immobilier · Villejuif'
  }
  const name = branches[new URL(offer.url).hostname]
  return name ? 'Century 21 '+name : offer.source
}
