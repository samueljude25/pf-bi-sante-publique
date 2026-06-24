-- =============================================================================
-- schema.sql
-- Dashboard de pilotage sanitaire — Structure de santé publique (Congo)
-- Auteur : Samuel Jude Sendzi — Chef de Projet Digital & Consultant SI
-- Version : 1.0 | 2025
-- =============================================================================
-- Ce schéma définit toutes les tables du système de pilotage sanitaire.
-- Moteur cible : MySQL 8.0+ (compatible MariaDB 10.5+)
-- =============================================================================

SET FOREIGN_KEY_CHECKS = 0;
DROP TABLE IF EXISTS stocks_medicaments;
DROP TABLE IF EXISTS consultations;
DROP TABLE IF EXISTS patients;
DROP TABLE IF EXISTS personnel_medical;
DROP TABLE IF EXISTS medicaments;
DROP TABLE IF EXISTS maladies;
DROP TABLE IF EXISTS structures_sante;
SET FOREIGN_KEY_CHECKS = 1;

-- -----------------------------------------------------------------------------
-- TABLE : structures_sante
-- Dimension principale : hôpitaux, CSI, dispensaires, maternités
-- -----------------------------------------------------------------------------
CREATE TABLE structures_sante (
    id_structure        VARCHAR(10)  NOT NULL,
    nom_structure       VARCHAR(120) NOT NULL,
    type_structure      VARCHAR(50)  NOT NULL COMMENT 'Hôpital général, CSI, Dispensaire, Maternité',
    ville               VARCHAR(60)  NOT NULL,
    region              VARCHAR(60)  NOT NULL COMMENT 'Département administratif du Congo',
    capacite_lits       SMALLINT     NOT NULL DEFAULT 0,
    service_urgences    ENUM('Oui','Non') NOT NULL DEFAULT 'Non',
    latitude            DECIMAL(9,4) NULL     COMMENT 'Coordonnée GPS — latitude',
    longitude           DECIMAL(9,4) NULL     COMMENT 'Coordonnée GPS — longitude',
    date_creation       DATE         NULL,
    date_insertion      TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP,

    PRIMARY KEY (id_structure),
    INDEX idx_ville     (ville),
    INDEX idx_region    (region),
    INDEX idx_type      (type_structure)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
  COMMENT='Référentiel des structures sanitaires suivies';

-- -----------------------------------------------------------------------------
-- TABLE : maladies
-- Dimension : catalogue des pathologies et paramètres épidémiologiques
-- -----------------------------------------------------------------------------
CREATE TABLE maladies (
    code_maladie                VARCHAR(10)  NOT NULL,
    nom_maladie                 VARCHAR(100) NOT NULL,
    categorie                   VARCHAR(50)  NOT NULL COMMENT 'Infectieuse, Chronique, Traumatique, Nutritionnelle',
    agent_pathogene             VARCHAR(120) NULL,
    declaration_obligatoire     ENUM('Oui','Non') NOT NULL DEFAULT 'Non',
    seuil_alerte_hebdo          SMALLINT     NOT NULL DEFAULT 10
                                COMMENT 'Nombre de cas/semaine déclenchant une alerte',
    duree_moyenne_sejour_jours  DECIMAL(5,1) NOT NULL DEFAULT 3.0
                                COMMENT 'Durée moyenne de séjour de référence (OMS)',
    taux_letalite_ref_pct       DECIMAL(5,2) NOT NULL DEFAULT 1.0
                                COMMENT 'Taux de létalité de référence en %',
    date_insertion              TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP,

    PRIMARY KEY (code_maladie),
    INDEX idx_categorie (categorie),
    INDEX idx_declaration (declaration_obligatoire)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
  COMMENT='Catalogue des pathologies avec paramètres OMS de référence';

-- -----------------------------------------------------------------------------
-- TABLE : personnel_medical
-- Dimension : soignants affectés aux structures
-- -----------------------------------------------------------------------------
CREATE TABLE personnel_medical (
    id_personnel    VARCHAR(10)  NOT NULL,
    nom             VARCHAR(60)  NOT NULL,
    prenom          VARCHAR(60)  NOT NULL,
    sexe            ENUM('M','F') NOT NULL,
    date_naissance  DATE         NULL,
    role            VARCHAR(80)  NOT NULL,
    specialite      VARCHAR(80)  NULL,
    id_structure    VARCHAR(10)  NOT NULL,
    date_embauche   DATE         NULL,
    statut          VARCHAR(20)  NOT NULL DEFAULT 'Actif'
                    COMMENT 'Actif, Congé, Formation, Détaché',
    telephone       VARCHAR(20)  NULL,
    date_insertion  TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP,

    PRIMARY KEY (id_personnel),
    FOREIGN KEY fk_personnel_structure (id_structure)
        REFERENCES structures_sante(id_structure)
        ON UPDATE CASCADE ON DELETE RESTRICT,
    INDEX idx_role      (role),
    INDEX idx_statut    (statut),
    INDEX idx_structure_pers (id_structure)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
  COMMENT='Personnel médical et paramédical par structure';

-- -----------------------------------------------------------------------------
-- TABLE : medicaments
-- Dimension : catalogue des médicaments essentiels
-- -----------------------------------------------------------------------------
CREATE TABLE medicaments (
    code_medicament         VARCHAR(10)  NOT NULL,
    nom_medicament          VARCHAR(150) NOT NULL,
    classe_therapeutique    VARCHAR(60)  NOT NULL,
    forme_galenique         VARCHAR(30)  NOT NULL COMMENT 'Comprimé, Injectable, Sachet, Capsule',
    dosage                  VARCHAR(40)  NULL,
    prix_unitaire_fcfa      INT          NOT NULL DEFAULT 0,
    stock_minimum_alerte    INT          NOT NULL DEFAULT 100
                            COMMENT 'Seuil en dessous duquel le stock est critique',
    fournisseur             VARCHAR(80)  NULL,
    date_insertion          TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP,

    PRIMARY KEY (code_medicament),
    INDEX idx_classe    (classe_therapeutique),
    INDEX idx_forme     (forme_galenique)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
  COMMENT='Catalogue des médicaments essentiels (liste OMS adaptée)';

-- -----------------------------------------------------------------------------
-- TABLE : patients
-- Dimension : patients enregistrés dans le système
-- -----------------------------------------------------------------------------
CREATE TABLE patients (
    id_patient              VARCHAR(10)  NOT NULL,
    nom                     VARCHAR(60)  NOT NULL,
    prenom                  VARCHAR(60)  NOT NULL,
    sexe                    ENUM('M','F') NOT NULL,
    date_naissance          DATE         NULL,
    ville_residence         VARCHAR(60)  NULL,
    id_structure_reference  VARCHAR(10)  NULL COMMENT 'Structure sanitaire de rattachement habituelle',
    groupe_sanguin          VARCHAR(5)   NULL,
    assurance               VARCHAR(40)  NULL DEFAULT 'Aucune',
    contact_urgence         VARCHAR(20)  NULL,
    date_enregistrement     DATE         NOT NULL,
    date_insertion          TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP,

    PRIMARY KEY (id_patient),
    FOREIGN KEY fk_patient_structure (id_structure_reference)
        REFERENCES structures_sante(id_structure)
        ON UPDATE CASCADE ON DELETE SET NULL,
    INDEX idx_ville_pat     (ville_residence),
    INDEX idx_date_enreg    (date_enregistrement),
    INDEX idx_sexe_pat      (sexe)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
  COMMENT='Registre des patients — données anonymisées';

-- -----------------------------------------------------------------------------
-- TABLE : consultations
-- Fait central : chaque passage en structure de santé
-- -----------------------------------------------------------------------------
CREATE TABLE consultations (
    id_consultation     VARCHAR(10)     NOT NULL,
    id_patient          VARCHAR(10)     NOT NULL,
    id_structure        VARCHAR(10)     NOT NULL,
    id_medecin          VARCHAR(10)     NULL     COMMENT 'Personnel ayant pris en charge',
    code_maladie        VARCHAR(10)     NOT NULL,
    date_admission      DATE            NOT NULL,
    date_sortie         DATE            NULL     COMMENT 'NULL si patient encore hospitalisé',
    duree_sejour_jours  SMALLINT        NULL     COMMENT 'Calculé à la sortie',
    mode_admission      VARCHAR(20)     NOT NULL DEFAULT 'Programmé'
                        COMMENT 'Urgence, Programmé, Référence',
    type_consultation   VARCHAR(20)     NOT NULL DEFAULT 'Ambulatoire'
                        COMMENT 'Hospitalisation, Ambulatoire, Urgence',
    issue               VARCHAR(40)     NOT NULL DEFAULT 'En cours'
                        COMMENT 'Guérison, Amélioration, Transfert, Décès, Contre avis médical, En cours',
    cout_fcfa           INT             NULL     COMMENT 'Coût total de la prise en charge en FCFA',
    observations        TEXT            NULL,
    date_insertion      TIMESTAMP       NOT NULL DEFAULT CURRENT_TIMESTAMP,

    PRIMARY KEY (id_consultation),
    FOREIGN KEY fk_cons_patient  (id_patient)   REFERENCES patients(id_patient)           ON UPDATE CASCADE ON DELETE RESTRICT,
    FOREIGN KEY fk_cons_struct   (id_structure) REFERENCES structures_sante(id_structure)  ON UPDATE CASCADE ON DELETE RESTRICT,
    FOREIGN KEY fk_cons_medecin  (id_medecin)   REFERENCES personnel_medical(id_personnel) ON UPDATE CASCADE ON DELETE SET NULL,
    FOREIGN KEY fk_cons_maladie  (code_maladie) REFERENCES maladies(code_maladie)          ON UPDATE CASCADE ON DELETE RESTRICT,

    INDEX idx_date_adm      (date_admission),
    INDEX idx_date_sortie   (date_sortie),
    INDEX idx_maladie_cons  (code_maladie),
    INDEX idx_structure_cons(id_structure),
    INDEX idx_issue         (issue),
    INDEX idx_type_cons     (type_consultation)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
  COMMENT='Table de faits principale : toutes les consultations/hospitalisations';

-- -----------------------------------------------------------------------------
-- TABLE : stocks_medicaments
-- Fait : historique mensuel des niveaux de stock par structure et médicament
-- -----------------------------------------------------------------------------
CREATE TABLE stocks_medicaments (
    id_stock            VARCHAR(10)     NOT NULL,
    id_structure        VARCHAR(10)     NOT NULL,
    code_medicament     VARCHAR(10)     NOT NULL,
    date_releve         DATE            NOT NULL COMMENT 'Premier jour du mois de relevé',
    stock_debut_mois    INT             NOT NULL DEFAULT 0,
    entrees_mois        INT             NOT NULL DEFAULT 0 COMMENT 'Réceptions / commandes',
    sorties_mois        INT             NOT NULL DEFAULT 0 COMMENT 'Dispensations / utilisations',
    stock_fin_mois      INT             NOT NULL DEFAULT 0,
    seuil_alerte        INT             NOT NULL DEFAULT 100,
    statut_stock        ENUM('Normal','Faible','Critique') NOT NULL DEFAULT 'Normal',
    date_insertion      TIMESTAMP       NOT NULL DEFAULT CURRENT_TIMESTAMP,

    PRIMARY KEY (id_stock),
    UNIQUE KEY uq_stock_mensuel (id_structure, code_medicament, date_releve),
    FOREIGN KEY fk_stock_struct (id_structure)   REFERENCES structures_sante(id_structure) ON UPDATE CASCADE ON DELETE RESTRICT,
    FOREIGN KEY fk_stock_med    (code_medicament) REFERENCES medicaments(code_medicament)  ON UPDATE CASCADE ON DELETE RESTRICT,

    INDEX idx_date_stock    (date_releve),
    INDEX idx_statut_stock  (statut_stock),
    INDEX idx_struct_stock  (id_structure)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
  COMMENT='Historique mensuel des stocks de médicaments par structure';

-- =============================================================================
-- FIN DU SCHÉMA
-- =============================================================================
