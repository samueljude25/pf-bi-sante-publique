-- =============================================================================
-- kpi_mortalite.sql
-- KPI : Taux de mortalité par pathologie, par structure, par période
-- Dashboard de pilotage sanitaire — Congo
-- =============================================================================

-- ── 1. Taux de mortalité global (toutes pathologies, toutes structures) ──────
SELECT
    COUNT(*)                                          AS total_consultations,
    SUM(CASE WHEN issue = 'Décès' THEN 1 ELSE 0 END) AS total_deces,
    ROUND(
        SUM(CASE WHEN issue = 'Décès' THEN 1 ELSE 0 END)
        / COUNT(*) * 100, 2
    )                                                 AS taux_mortalite_global_pct
FROM consultations
WHERE date_sortie IS NOT NULL;  -- Exclure les hospitalisations en cours


-- ── 2. Mortalité par pathologie (classement décroissant) ─────────────────────
SELECT
    m.nom_maladie,
    m.categorie,
    m.taux_letalite_ref_pct                            AS letalite_reference_oms,
    COUNT(c.id_consultation)                           AS total_cas,
    SUM(CASE WHEN c.issue = 'Décès' THEN 1 ELSE 0 END) AS deces,
    ROUND(
        SUM(CASE WHEN c.issue = 'Décès' THEN 1 ELSE 0 END)
        / COUNT(c.id_consultation) * 100, 2
    )                                                  AS taux_letalite_observe_pct,
    ROUND(
        (SUM(CASE WHEN c.issue = 'Décès' THEN 1 ELSE 0 END) / COUNT(c.id_consultation) * 100)
        - m.taux_letalite_ref_pct, 2
    )                                                  AS ecart_vs_reference_pct
FROM consultations c
JOIN maladies m ON c.code_maladie = m.code_maladie
WHERE c.date_sortie IS NOT NULL
GROUP BY m.code_maladie, m.nom_maladie, m.categorie, m.taux_letalite_ref_pct
HAVING total_cas >= 10  -- Seuil de significativité statistique
ORDER BY taux_letalite_observe_pct DESC;


-- ── 3. Mortalité par structure sanitaire ─────────────────────────────────────
SELECT
    s.nom_structure,
    s.type_structure,
    s.ville,
    s.region,
    COUNT(c.id_consultation)                            AS total_cas,
    SUM(CASE WHEN c.issue = 'Décès' THEN 1 ELSE 0 END) AS deces,
    ROUND(
        SUM(CASE WHEN c.issue = 'Décès' THEN 1 ELSE 0 END)
        / COUNT(c.id_consultation) * 100, 2
    )                                                   AS taux_mortalite_pct,
    ROUND(AVG(c.duree_sejour_jours), 1)                 AS dms_jours
FROM consultations c
JOIN structures_sante s ON c.id_structure = s.id_structure
WHERE c.date_sortie IS NOT NULL
GROUP BY s.id_structure, s.nom_structure, s.type_structure, s.ville, s.region
ORDER BY taux_mortalite_pct DESC;


-- ── 4. Évolution mensuelle de la mortalité (2024-2025) ───────────────────────
SELECT
    DATE_FORMAT(c.date_sortie, '%Y-%m') AS annee_mois,
    YEAR(c.date_sortie)                 AS annee,
    MONTH(c.date_sortie)                AS mois,
    COUNT(*)                            AS sorties_totales,
    SUM(CASE WHEN c.issue = 'Décès' THEN 1 ELSE 0 END) AS deces,
    ROUND(
        SUM(CASE WHEN c.issue = 'Décès' THEN 1 ELSE 0 END)
        / COUNT(*) * 100, 2
    )                                   AS taux_mortalite_mensuel_pct
FROM consultations c
WHERE c.date_sortie IS NOT NULL
  AND c.date_sortie BETWEEN '2024-01-01' AND '2025-12-31'
GROUP BY DATE_FORMAT(c.date_sortie, '%Y-%m'), YEAR(c.date_sortie), MONTH(c.date_sortie)
ORDER BY annee_mois;


-- ── 5. Mortalité pédiatrique (moins de 5 ans) — indicateur OMS prioritaire ───
SELECT
    m.nom_maladie,
    COUNT(c.id_consultation)                            AS cas_enfants,
    SUM(CASE WHEN c.issue = 'Décès' THEN 1 ELSE 0 END) AS deces_enfants,
    ROUND(
        SUM(CASE WHEN c.issue = 'Décès' THEN 1 ELSE 0 END)
        / COUNT(c.id_consultation) * 100, 2
    )                                                   AS taux_mortalite_pediatrique_pct
FROM consultations c
JOIN patients p ON c.id_patient = p.id_patient
JOIN maladies m ON c.code_maladie = m.code_maladie
WHERE c.date_sortie IS NOT NULL
  AND TIMESTAMPDIFF(YEAR, p.date_naissance, c.date_admission) < 5
GROUP BY m.code_maladie, m.nom_maladie
HAVING cas_enfants >= 5
ORDER BY taux_mortalite_pediatrique_pct DESC;


-- ── 6. Mortalité par mode d'admission ────────────────────────────────────────
SELECT
    c.mode_admission,
    COUNT(*)                                            AS total_cas,
    SUM(CASE WHEN c.issue = 'Décès' THEN 1 ELSE 0 END) AS deces,
    ROUND(
        SUM(CASE WHEN c.issue = 'Décès' THEN 1 ELSE 0 END)
        / COUNT(*) * 100, 2
    )                                                   AS taux_mortalite_pct,
    ROUND(AVG(c.duree_sejour_jours), 1)                 AS dms_moy_jours
FROM consultations c
WHERE c.date_sortie IS NOT NULL
GROUP BY c.mode_admission
ORDER BY taux_mortalite_pct DESC;
