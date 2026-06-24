# Pages du Dashboard Power BI — Pilotage Sanitaire
## Projet : Santé Publique Congo | Samuel Jude Sendzi

Ce document décrit la structure, les visuels et les interactions des 5 pages
du rapport Power BI de pilotage sanitaire.

---

## Page 1 — Vue Exécutive

**Objectif** : Synthèse instantanée de la situation sanitaire pour les décideurs
(directeurs de structures, responsables ministériels).

### Visuels

| Visuel | Type | Données affichées |
|---|---|---|
| KPI 1 | Carte (Card) | Total consultations — période sélectionnée |
| KPI 2 | Carte | Taux de mortalité global (%) avec flèche MoM |
| KPI 3 | Carte | Taux d'occupation moyen des lits (%) |
| KPI 4 | Carte | Alertes stocks critiques (nombre) |
| KPI 5 | Carte | Patients actuellement hospitalisés |
| Graphique | Courbe (Line Chart) | Évolution mensuelle consultations 2024-2025 |
| Tableau | Matrice | KPIs par région : consultations, décès, taux mortalité, DMS |
| Camembert | Donut Chart | Répartition consultations par type de structure |
| Jauges | Gauge | Taux d'occupation lits (seuil 80%, max 120%) |
| Alerte | Visuel texte conditionnel | Pathologies en situation d'alerte épidémique |

### Filtres (slicers)
- Sélecteur Année / Mois (DIM_Calendrier)
- Région (DIM_Structures)
- Type de structure

### Interactivité
- Clic sur une région dans la matrice → filtre toute la page
- Bouton de navigation vers les pages détaillées
- Signets : vue "Alerte" vs vue "Standard"

### Palette de couleurs
- Rouge `#C00000` : indicateurs critiques (mortalité > 10%, stock critique)
- Orange `#FF8C00` : vigilance (mortalité 5-10%, stock faible)
- Vert `#70AD47` : situation normale
- Bleu `#0070C0` : couleur principale des graphiques
- Fond : `#F5F5F5` (gris clair)

---

## Page 2 — Flux Patients

**Objectif** : Analyse détaillée des flux d'admission, de séjour et de sortie.
Suivi de la capacité hospitalière et de la durée de prise en charge.

### Visuels

| Visuel | Type | Données affichées |
|---|---|---|
| Graphique barres | Bar Chart (empilé) | Admissions par mois, coloré par mode d'admission |
| Graphique courbe | Line Chart | Sorties vs admissions (flux net mensuel) |
| Tableau | Table | Détail par structure : admissions, sorties, en cours, DMS |
| Histogramme | Column Chart | Répartition durée de séjour (0-3j, 4-7j, 8-14j, >14j) |
| Graphique | Waterfall Chart | Flux mensuel : entrées - sorties = variation stock patients |
| KPI | Carte | DMS observée vs DMS référence OMS |
| Diagramme | Funnel | Séquence : Admissions → Hospitalisations → Sorties → Guérisons |
| Carte | Treemap | Poids de chaque structure dans le volume total |

### Filtres
- Période (date_admission)
- Structure sanitaire
- Type de consultation (Hospitalisation / Ambulatoire / Urgence)
- Mode d'admission (Urgence / Programmé / Référence)
- Issue (Guérison / Décès / Transfert / En cours)
- Tranche d'âge

### Mesures DAX clés utilisées
- `Total Consultations`
- `Hospitalisations`
- `Admissions Urgence`
- `Durée Moyenne Séjour (jours)`
- `Taux Occupation Lits %`
- `Patients En Cours`
- `Taux Guérison %`

### Drill-through
- Clic droit sur un mois → accès à la liste des consultations de ce mois
- Clic sur une structure → page de détail de la structure

---

## Page 3 — Épidémiologie

**Objectif** : Cartographie des pathologies par zone géographique.
Détection précoce des épidémies et suivi des indicateurs de l'OMS.

### Visuels

| Visuel | Type | Données affichées |
|---|---|---|
| Carte | ArcGIS / Carte de bulles | Incidence par pathologie et par ville (taille = volume) |
| Graphique | Column Chart (groupé) | Top 10 pathologies — comparaison 2024 vs 2025 |
| Graphique | Line Chart (multi-séries) | Évolution mensuelle : Paludisme, IRA, Diarrhée |
| Heatmap | Matrix conditionnelle | Pathologies × Mois (intensité = nb de cas) |
| KPI | Carte | Taux d'incidence Paludisme pour 10 000 habitants |
| Tableau | Table | Alertes épidémiques actives avec niveau (Normal/Vigilance/Alerte) |
| Graphique | Pie Chart | Répartition par catégorie : Infectieuse / Chronique / Traumatique |
| KPI | Carte | % cas pédiatriques (< 5 ans) — indicateur OMS |

### Indicateurs OMS suivis
1. **Taux d'incidence** : nouveaux cas pour 10 000 habitants
2. **Taux de létalité** : décès / cas confirmés (%)
3. **Taux d'attaque** : cas / population exposée (épidémies)
4. **Seuil d'alerte hebdomadaire** : comparaison aux valeurs de référence
5. **Ratio mortalité pédiatrique** : décès < 5 ans / total décès

### Filtres
- Pathologie (DIM_Maladies)
- Région / Ville
- Catégorie de maladie
- Déclaration obligatoire (Oui/Non)
- Période

### Alertes visuelles
- Indicateur rouge clignotant si `Alerte Épidémique = "ALERTE"`
- Bande orange si `Alerte Épidémique = "VIGILANCE"`
- Annotation automatique sur la courbe : "Seuil OMS"

---

## Page 4 — Personnel & Ressources

**Objectif** : Pilotage des ressources humaines médicales.
Ratio personnel/patients, répartition par rôle, disponibilité et charge de travail.

### Visuels

| Visuel | Type | Données affichées |
|---|---|---|
| KPI | Carte | Total personnel actif |
| KPI | Carte | Ratio patients par médecin (mois courant) |
| KPI | Carte | % personnel actif vs total effectif |
| Graphique | Bar Chart (horizontal) | Répartition du personnel par rôle |
| Graphique | Column Chart | Personnel par structure (actif / congé / formation) |
| Tableau | Matrice | Structure × Rôle : nombre de personnel |
| Graphique | Gauge | Ratio patients/médecin vs seuil OMS recommandé (1/1000) |
| Graphique | Scatter Plot | Corrélation : Nb soignants vs Taux mortalité par structure |
| Donut | Donut Chart | Répartition par sexe du personnel |

### Filtres
- Rôle du personnel
- Spécialité
- Statut (Actif / Congé / Formation)
- Structure
- Région

### Mesures DAX clés
- `Personnel Actif`
- `Ratio Patients / Médecin`
- `Infirmiers Actifs`
- Mesure calculée : `Charge Médecin = [Total Consultations] / [Nb Médecins]`

### Insights attendus
- Structures sous-dotées en personnel médical
- Corrélation entre personnel soignant et résultats cliniques
- Pics de congés vs pics d'activité (saisonnalité)

---

## Page 5 — Stocks & Médicaments

**Objectif** : Gestion préventive des ruptures de stock.
Suivi de la disponibilité des médicaments essentiels par structure.

### Visuels

| Visuel | Type | Données affichées |
|---|---|---|
| KPI | Carte | Nombre d'alertes critiques (rouge si > 0) |
| KPI | Carte | Nombre d'alertes faibles (orange) |
| KPI | Carte | Taux de disponibilité médicaments (%) |
| KPI | Carte | Valeur totale des stocks (FCFA) |
| Tableau | Table | Médicaments critiques : stock actuel, jours couverture, tendance |
| Graphique | Line Chart | Évolution stock sur 12 mois — médicament sélectionné |
| Graphique | Bar Chart | Top 10 médicaments par volume de sorties (consommation) |
| Heatmap | Matrix conditionnelle | Médicament × Structure — statut stock (vert/orange/rouge) |
| Jauge | Gauge | Jours de couverture moyen vs objectif 60 jours |
| Graphique | Waterfall | Mouvement stock : début + entrées - sorties = fin de mois |

### Filtres
- Classe thérapeutique (Antipaludéen, Antibiotique, Antirétroviral...)
- Statut stock (Normal / Faible / Critique)
- Structure sanitaire
- Région
- Mois de relevé

### Mesures DAX clés
- `Alertes Stock Critique`
- `Alertes Stock Faible`
- `Taux Disponibilité Médicaments %`
- `Valeur Stocks FCFA`
- `Jours Couverture Moyen`

### Formatage conditionnel (Heatmap)
- `Critique` → fond rouge `#C00000`, texte blanc
- `Faible` → fond orange `#FF8C00`, texte noir
- `Normal` → fond vert clair `#E2EFDA`, texte noir

### Alertes automatiques
- Icône exclamation rouge si stock < seuil d'alerte
- Texte dynamique : "X médicament(s) en rupture — Commander immédiatement"
- Tendance affichée avec flèche (▲ Hausse / ▼ Baisse / → Stable)

---

## Navigation entre pages

```
[Page 1 — Vue Exécutive]
    ├─► [Page 2 — Flux Patients]     (bouton "Détail Flux")
    ├─► [Page 3 — Épidémiologie]     (bouton "Carte Épidémio")
    ├─► [Page 4 — Personnel]         (bouton "Ressources Humaines")
    └─► [Page 5 — Stocks]            (bouton "Pharmacie / Stocks")

Chaque page dispose :
  - Barre de navigation latérale ou en haut avec icônes
  - Bouton "Retour à l'accueil" (Page 1)
  - Filtre de période toujours visible (slicers synchronisés)
```

---

## Configuration technique Power BI

- **Version Power BI Desktop** : Mars 2025 ou supérieure
- **Source de données** : MySQL via connecteur ODBC ou import CSV
- **Mode de connexion** : Import (actualisation planifiée hebdomadaire)
- **Langue DAX** : Français
- **Thème** : Thème personnalisé (couleurs Congo — vert, rouge, jaune)
- **Format** : `.pbix` (fichier Power BI Desktop)
- **Publication** : Power BI Service (workspace partagé)
- **Actualisation** : Planifiée tous les lundis à 6h00
