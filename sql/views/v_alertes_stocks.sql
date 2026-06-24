-- =============================================================================
-- v_alertes_stocks.sql
-- Vue analytique : alertes de rupture et niveaux de stocks médicaments
-- Calcul : statut courant, tendance, jours de couverture estimés
-- Dashboard de pilotage sanitaire — Congo
-- =============================================================================

CREATE OR REPLACE VIEW v_alertes_stocks AS
WITH dernier_releve AS (
    -- Dernier relevé disponible par structure × médicament
    SELECT
        id_structure,
        code_medicament,
        MAX(date_releve) AS date_dernier_releve
    FROM stocks_medicaments
    GROUP BY id_structure, code_medicament
),
stock_courant AS (
    -- Données du relevé le plus récent
    SELECT
        sm.id_structure,
        sm.code_medicament,
        sm.date_releve,
        sm.stock_fin_mois AS stock_actuel,
        sm.seuil_alerte,
        sm.statut_stock,
        sm.sorties_mois  AS consommation_dernier_mois
    FROM stocks_medicaments sm
    JOIN dernier_releve dr
        ON sm.id_structure    = dr.id_structure
       AND sm.code_medicament = dr.code_medicament
       AND sm.date_releve     = dr.date_dernier_releve
),
stock_precedent AS (
    -- Relevé du mois précédent (pour calculer la tendance)
    SELECT
        sm.id_structure,
        sm.code_medicament,
        sm.stock_fin_mois AS stock_mois_precedent,
        sm.sorties_mois   AS conso_mois_precedent
    FROM stocks_medicaments sm
    JOIN dernier_releve dr
        ON sm.id_structure    = dr.id_structure
       AND sm.code_medicament = dr.code_medicament
    WHERE sm.date_releve = DATE_FORMAT(
        DATE_SUB(dr.date_dernier_releve, INTERVAL 1 MONTH),
        '%Y-%m-01'
    )
)
SELECT
    sc.id_structure,
    s.nom_structure,
    s.ville,
    s.region,
    s.type_structure,

    sc.code_medicament,
    med.nom_medicament,
    med.classe_therapeutique,
    med.forme_galenique,
    med.fournisseur,
    med.prix_unitaire_fcfa,

    sc.date_releve         AS date_dernier_releve,
    sc.stock_actuel,
    sc.seuil_alerte,
    sc.statut_stock,
    sc.consommation_dernier_mois,

    -- ── Jours de couverture estimés ──
    -- Hypothèse : consommation quotidienne = conso mois / 30
    ROUND(
        CASE
            WHEN sc.consommation_dernier_mois > 0
            THEN sc.stock_actuel / (sc.consommation_dernier_mois / 30.0)
            ELSE 999
        END,
        0
    ) AS jours_couverture_estimes,

    -- ── Niveau de couverture en % du seuil ──
    ROUND(
        CASE
            WHEN sc.seuil_alerte > 0
            THEN sc.stock_actuel / sc.seuil_alerte * 100
            ELSE 100
        END,
        1
    ) AS pct_vs_seuil,

    -- ── Tendance (mois actuel vs mois précédent) ──
    COALESCE(sp.stock_mois_precedent, sc.stock_actuel) AS stock_mois_precedent,
    sc.stock_actuel - COALESCE(sp.stock_mois_precedent, sc.stock_actuel) AS variation_stock,
    CASE
        WHEN sc.stock_actuel > COALESCE(sp.stock_mois_precedent, sc.stock_actuel) THEN 'Hausse'
        WHEN sc.stock_actuel < COALESCE(sp.stock_mois_precedent, sc.stock_actuel) THEN 'Baisse'
        ELSE 'Stable'
    END AS tendance_stock,

    -- ── Priorité d'alerte ──
    CASE
        WHEN sc.statut_stock = 'Critique'
             AND ROUND(sc.stock_actuel / NULLIF(sc.consommation_dernier_mois / 30.0, 0), 0) < 7
             THEN 'URGENT — Rupture imminente (<7j)'
        WHEN sc.statut_stock = 'Critique' THEN 'CRITIQUE — Commander immédiatement'
        WHEN sc.statut_stock = 'Faible'   THEN 'VIGILANCE — Commander sous 2 semaines'
        ELSE 'Normal'
    END AS libelle_alerte,

    -- ── Valeur financière du stock ──
    sc.stock_actuel * med.prix_unitaire_fcfa AS valeur_stock_fcfa

FROM stock_courant sc
JOIN structures_sante s   ON sc.id_structure    = s.id_structure
JOIN medicaments      med ON sc.code_medicament = med.code_medicament
LEFT JOIN stock_precedent sp
    ON sc.id_structure    = sp.id_structure
   AND sc.code_medicament = sp.code_medicament;

-- =============================================================================
-- Exemples d'utilisation
-- =============================================================================
-- Alertes critiques actuelles :
--   SELECT nom_structure, nom_medicament, stock_actuel, jours_couverture_estimes
--   FROM v_alertes_stocks
--   WHERE statut_stock IN ('Critique','Faible')
--   ORDER BY jours_couverture_estimes ASC;
--
-- Valeur totale des stocks par structure :
--   SELECT nom_structure, SUM(valeur_stock_fcfa) AS valeur_totale
--   FROM v_alertes_stocks
--   GROUP BY nom_structure ORDER BY valeur_totale DESC;
