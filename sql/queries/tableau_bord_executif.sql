-- =============================================================================
-- tableau_bord_executif.sql
-- Requêtes du tableau de bord exécutif — KPIs synthétiques
-- Destiné aux directeurs de structures et aux responsables de la santé publique
-- Dashboard de pilotage sanitaire — Congo
-- =============================================================================

-- ── 1. KPIs globaux du mois courant (à paramétrer : mois/année cible) ─────────
SET @annee_cible = 2025;
SET @mois_cible  = 10;  -- Octobre (exemple)

SELECT
    'Période'                               AS indicateur,
    CONCAT(@annee_cible, '-', LPAD(@mois_cible, 2, '0')) AS valeur,
    ''                                      AS unite

UNION ALL

SELECT
    'Admissions totales',
    CAST(COUNT(*) AS CHAR),
    'consultations'
FROM consultations
WHERE YEAR(date_admission) = @annee_cible AND MONTH(date_admission) = @mois_cible

UNION ALL

SELECT
    'Décès',
    CAST(SUM(CASE WHEN issue = 'Décès' THEN 1 ELSE 0 END) AS CHAR),
    'patients'
FROM consultations
WHERE YEAR(date_admission) = @annee_cible AND MONTH(date_admission) = @mois_cible

UNION ALL

SELECT
    'Taux de mortalité',
    CAST(ROUND(SUM(CASE WHEN issue = 'Décès' THEN 1 ELSE 0 END) / COUNT(*) * 100, 2) AS CHAR),
    '%'
FROM consultations
WHERE YEAR(date_admission) = @annee_cible AND MONTH(date_admission) = @mois_cible
  AND date_sortie IS NOT NULL

UNION ALL

SELECT
    'Structures en surcharge',
    CAST(COUNT(DISTINCT id_structure) AS CHAR),
    'structures'
FROM v_performance_structures
WHERE annee = @annee_cible AND mois = @mois_cible AND niveau_occupation = 'Surchargé'

UNION ALL

SELECT
    'Alertes stocks critiques',
    CAST(COUNT(*) AS CHAR),
    'références médicaments'
FROM v_alertes_stocks
WHERE statut_stock = 'Critique';


-- ── 2. Résumé exécutif annuel 2025 ───────────────────────────────────────────
SELECT
    YEAR(c.date_admission)                              AS annee,
    COUNT(DISTINCT c.id_patient)                        AS patients_distincts,
    COUNT(c.id_consultation)                            AS consultations_totales,
    SUM(CASE WHEN c.issue = 'Décès' THEN 1 ELSE 0 END) AS total_deces,
    ROUND(
        SUM(CASE WHEN c.issue = 'Décès' THEN 1 ELSE 0 END)
        / NULLIF(COUNT(CASE WHEN c.date_sortie IS NOT NULL THEN 1 END), 0)
        * 100, 2
    )                                                   AS taux_mortalite_annuel_pct,
    ROUND(AVG(c.duree_sejour_jours), 1)                 AS dms_annuelle_jours,
    SUM(c.cout_fcfa)                                    AS recettes_totales_fcfa,
    ROUND(AVG(c.cout_fcfa), 0)                          AS cout_moyen_consultation_fcfa,
    COUNT(DISTINCT c.id_structure)                      AS structures_actives
FROM consultations c
WHERE YEAR(c.date_admission) = 2025
GROUP BY YEAR(c.date_admission);


-- ── 3. Top 5 structures par volume d'activité ─────────────────────────────────
SELECT
    s.nom_structure,
    s.type_structure,
    s.ville,
    COUNT(c.id_consultation)   AS volume_consultations,
    ROUND(
        COUNT(c.id_consultation) / (
            SELECT COUNT(*) FROM consultations WHERE YEAR(date_admission) = 2025
        ) * 100, 1
    )                          AS part_activite_pct
FROM consultations c
JOIN structures_sante s ON c.id_structure = s.id_structure
WHERE YEAR(c.date_admission) = 2025
GROUP BY s.id_structure, s.nom_structure, s.type_structure, s.ville
ORDER BY volume_consultations DESC
LIMIT 5;


-- ── 4. Alerte épidémique — pathologies au-dessus du seuil ────────────────────
SELECT
    m.nom_maladie,
    m.seuil_alerte_hebdo,
    COUNT(c.id_consultation)                    AS cas_4_dernieres_semaines,
    ROUND(COUNT(c.id_consultation) / 4, 0)      AS moy_hebdomadaire_estimee,
    CASE
        WHEN ROUND(COUNT(c.id_consultation) / 4, 0) >= m.seuil_alerte_hebdo
             THEN 'ALERTE EPIDEMIQUE'
        WHEN ROUND(COUNT(c.id_consultation) / 4, 0) >= m.seuil_alerte_hebdo * 0.75
             THEN 'Vigilance'
        ELSE 'Situation normale'
    END                                         AS niveau_alerte
FROM consultations c
JOIN maladies m ON c.code_maladie = m.code_maladie
WHERE c.date_admission >= DATE_SUB(CURDATE(), INTERVAL 28 DAY)
GROUP BY m.code_maladie, m.nom_maladie, m.seuil_alerte_hebdo
HAVING niveau_alerte != 'Situation normale'
ORDER BY moy_hebdomadaire_estimee DESC;


-- ── 5. Tableau synthèse : indicateurs OMS par région ─────────────────────────
SELECT
    s.region,
    COUNT(DISTINCT s.id_structure)                      AS nb_structures,
    SUM(s.capacite_lits)                                AS total_lits,
    COUNT(c.id_consultation)                            AS total_consultations,
    SUM(CASE WHEN c.issue = 'Décès' THEN 1 ELSE 0 END) AS deces,
    ROUND(
        SUM(CASE WHEN c.issue = 'Décès' THEN 1 ELSE 0 END)
        / NULLIF(COUNT(CASE WHEN c.date_sortie IS NOT NULL THEN 1 END), 0) * 100, 2
    )                                                   AS taux_mortalite_pct,
    ROUND(AVG(c.duree_sejour_jours), 1)                 AS dms_jours,
    COUNT(DISTINCT per.id_personnel)                    AS nb_soignants
FROM structures_sante s
LEFT JOIN consultations       c   ON c.id_structure = s.id_structure
                                  AND YEAR(c.date_admission) = 2025
LEFT JOIN personnel_medical   per ON per.id_structure = s.id_structure
                                  AND per.statut = 'Actif'
GROUP BY s.region
ORDER BY total_consultations DESC;


-- ── 6. Performance : structures avec taux mortalité > seuil critique ─────────
-- Seuil de référence : 5% de mortalité globale
SELECT
    s.nom_structure,
    s.ville,
    COUNT(c.id_consultation)                            AS cas_sortis,
    SUM(CASE WHEN c.issue = 'Décès' THEN 1 ELSE 0 END) AS deces,
    ROUND(
        SUM(CASE WHEN c.issue = 'Décès' THEN 1 ELSE 0 END)
        / COUNT(c.id_consultation) * 100, 2
    )                                                   AS taux_mortalite_pct,
    'ACTION REQUISE'                                    AS statut
FROM consultations c
JOIN structures_sante s ON c.id_structure = s.id_structure
WHERE c.date_sortie IS NOT NULL
  AND YEAR(c.date_admission) = 2025
GROUP BY s.id_structure, s.nom_structure, s.ville
HAVING taux_mortalite_pct > 5.0
   AND cas_sortis >= 20
ORDER BY taux_mortalite_pct DESC;
