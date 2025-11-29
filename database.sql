
-- ======================================================
-- FRA DATABASE SCHEMA - COMPLETE WITH ALL FORMS AND ANNEXURES
-- ======================================================

CREATE DATABASE IF NOT EXISTS fra
CHARACTER SET utf8mb4
COLLATE utf8mb4_general_ci;

USE fra;

-- ======================================================
-- IMPORTANT: Only dropping and recreating Annexure tables
-- All other tables remain intact
-- ======================================================

-- ==============================
-- 1. MAIN CLAIM TABLE (Approved/Rejected Only)
-- ==============================
CREATE TABLE IF NOT EXISTS claim (
    doc_id VARCHAR(100) PRIMARY KEY,
    form_type ENUM('A','B','C') NOT NULL,
    claim_type_name VARCHAR(10) AS (
        CASE
            WHEN form_type = 'A' THEN 'IFR'
            WHEN form_type IN ('B','C') THEN 'CFR'
            ELSE 'Unknown'
        END
    ) STORED,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    claimer_name VARCHAR(255),

    -- IDs
    state_id BIGINT,
    district_id BIGINT,
    tehsil_id BIGINT,
    gram_panchayat_id BIGINT,

    -- Names
    state_name VARCHAR(255),
    district_name VARCHAR(255),
    tehsil_name VARCHAR(255),
    gp_name VARCHAR(255),

    -- Status columns
    status ENUM('approved','rejected'),
    rejection_reason TEXT,
    
    INDEX idx_form_type (form_type),
    INDEX idx_status (status),
    INDEX idx_state (state_name),
    INDEX idx_district (district_name)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ==============================
-- 2. FORM A (Individual Forest Rights - IFR)
-- ==============================
CREATE TABLE IF NOT EXISTS claim_form_a (
    doc_id VARCHAR(100) PRIMARY KEY,
    claimer_name VARCHAR(255),
    
    -- Land extent details
    extent_habitation DECIMAL(15,2),
    extent_self_cultivation DECIMAL(15,2),
    
    -- Claim details
    disputed_land TEXT,
    pattas_leases TEXT,
    land_for_rehab TEXT,
    displaced_land_description TEXT,
    extent_forest_villages TEXT,
    other_traditional_rights TEXT,
    evidence_summary TEXT,

    -- Location
    state_name VARCHAR(255),
    district_name VARCHAR(255),
    tehsil_name VARCHAR(255),
    gp_name VARCHAR(255),

    -- Auto-generated IDs
    state_id BIGINT,
    district_id BIGINT,
    tehsil_id BIGINT,
    gram_panchayat_id BIGINT,

    -- Status
    status ENUM('approved','rejected') DEFAULT NULL,
    rejection_reason TEXT,
    
    -- Timestamps
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    
    INDEX idx_status (status),
    INDEX idx_district (district_name)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ==============================
-- 3. FORM B (Community Forest Rights - CFR)
-- ==============================
CREATE TABLE IF NOT EXISTS claim_form_b (
    doc_id VARCHAR(100) PRIMARY KEY,
    
    -- Field 1: Basic Information
    claimer_name VARCHAR(255),
    
    -- Field 1a and 1b: Community Type
    is_fdst ENUM('Yes','No') NOT NULL DEFAULT 'No',
    is_otfd ENUM('Yes','No') NOT NULL DEFAULT 'No',
    
    -- Fields 2-5: Location Information
    village_name VARCHAR(255),
    gp_name VARCHAR(255),
    tehsil_name VARCHAR(255),
    district_name VARCHAR(255),
    state_name VARCHAR(255),
    
    -- Auto-generated IDs
    state_id BIGINT,
    district_id BIGINT,
    tehsil_id BIGINT,
    gram_panchayat_id BIGINT,
    
    -- Nature of Community Rights Enjoyed
    community_nistar TEXT,
    minor_forest_produce TEXT,
    uses_entitlements TEXT,
    grazing_details TEXT,
    pastoral_access TEXT,
    community_tenure_details TEXT,
    biodiversity_access TEXT,
    other_traditional_rights TEXT,
    evidence_summary TEXT,
    
    -- Status and rejection
    status ENUM('approved','rejected') DEFAULT NULL,
    rejection_reason TEXT,
    
    -- Timestamps
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    
    INDEX idx_status (status),
    INDEX idx_district (district_name),
    INDEX idx_community_type (is_fdst, is_otfd)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ==============================
-- 4. FORM C (Community Forest Resource Rights with Map)
-- ==============================
CREATE TABLE IF NOT EXISTS claim_form_c (
    doc_id VARCHAR(100) PRIMARY KEY,
    
    -- Field 1: Village/Gram Sabha
    gram_sabha_name VARCHAR(255),
    
    -- Field 2: Gram Panchayat
    gp_name VARCHAR(255),
    
    -- Field 3: Tehsil/Taluka
    tehsil_name VARCHAR(255),
    
    -- Field 4: District
    district_name VARCHAR(255),
    
    -- State (predicted)
    state_name VARCHAR(255),
    
    -- Field 5: Names of members
    members_list TEXT,
    claimer_name VARCHAR(255),
    
    -- Auto-generated IDs
    state_id BIGINT,
    district_id BIGINT,
    tehsil_id BIGINT,
    gram_panchayat_id BIGINT,
    
    -- Field 6: Khasra/Compartment No.
    khasra_compartment TEXT,
    
    -- Field 7: Bordering Villages
    bordering_villages TEXT,
    
    -- Field 8: Evidence
    evidence_summary TEXT,
    
    -- Additional details
    area_description TEXT,
    map_details TEXT,
    
    -- Status and rejection
    status ENUM('approved','rejected') DEFAULT NULL,
    rejection_reason TEXT,
    
    -- Timestamps
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    
    INDEX idx_status (status),
    INDEX idx_district (district_name),
    INDEX idx_gram_sabha (gram_sabha_name)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ======================================================
-- 5. FRA CLAIM MASTER TABLE (For Annexures 2 & 3)
-- ======================================================
CREATE TABLE IF NOT EXISTS fra_claim_master (
    claim_id BIGINT AUTO_INCREMENT PRIMARY KEY,
    doc_id VARCHAR(100) NOT NULL UNIQUE,
    annexure_type ENUM('Annexure-2','Annexure-3','Annexure-4','Annexure-5') NOT NULL,
    claim_type_name VARCHAR(10) AS (
        CASE
            WHEN annexure_type IN ('Annexure-2','Annexure-3','Annexure-4') THEN 'CFR'
            ELSE 'Unknown'
        END
    ) STORED,
    community_name VARCHAR(255),
    state_id BIGINT,
    district_id BIGINT,
    tehsil_id BIGINT,
    gram_panchayat_id BIGINT,
    state_name VARCHAR(255),
    district_name VARCHAR(255),
    tehsil_name VARCHAR(255),
    gp_name VARCHAR(255),
    area DECIMAL(15,2),
    khasra_or_compartment_no TEXT,
    boundary_description TEXT,
    evidence_summary TEXT,
    status ENUM('approved','rejected'),
    rejection_reason TEXT,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_annexure_type (annexure_type),
    INDEX idx_status (status)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ======================================================
-- 6. ANNEXURE-2 (Title for Forest Land Under Occupation)
-- UPDATED VERSION WITH ALL FIELDS
-- ======================================================
DROP TABLE IF EXISTS annexure_2;
CREATE TABLE annexure_2 (
    id INT AUTO_INCREMENT PRIMARY KEY,
    doc_id VARCHAR(100) UNIQUE NOT NULL,
    community_name VARCHAR(255),
    father_mother_name VARCHAR(255),
    dependents VARCHAR(255),
    address TEXT,
    category ENUM('Scheduled Tribe','Other Traditional Forest Dweller','Both'),
    village_name VARCHAR(255),
    gp_name VARCHAR(255),
    tehsil_name VARCHAR(255),
    district_name VARCHAR(255),
    state_name VARCHAR(255),
    state_id BIGINT,
    district_id BIGINT,
    tehsil_id BIGINT,
    gram_panchayat_id BIGINT,
    nature_of_rights TEXT,
    area DECIMAL(15,2),
    area_unit VARCHAR(50) DEFAULT 'hectares',
    resource_details TEXT,
    boundary_description TEXT,
    evidence_summary TEXT,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_doc_id (doc_id),
    INDEX idx_district (district_name),
    INDEX idx_village (village_name)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ======================================================
-- 7) ANNEXURE-3 (Title to Community Forest Rights)
-- ======================================================
DROP TABLE IF EXISTS annexure_3;
CREATE TABLE annexure_3 (
    id INT AUTO_INCREMENT PRIMARY KEY,
    doc_id VARCHAR(100) UNIQUE NOT NULL,
    community_name VARCHAR(255),
    category ENUM('Scheduled Tribe','Other Traditional Forest Dweller','Both'),
    village_name VARCHAR(255),
    gp_name VARCHAR(255),
    tehsil_name VARCHAR(255),
    district_name VARCHAR(255),
    state_name VARCHAR(255),
    state_id BIGINT,
    district_id BIGINT,
    tehsil_id BIGINT,
    gram_panchayat_id BIGINT,
    nature_of_rights TEXT,
    conditions_if_any TEXT,
    area_description TEXT,
    boundary_description TEXT,
    khasra_or_compartment_no TEXT,
    bordering_villages TEXT,
    holders_list TEXT,
    evidence_summary TEXT,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_doc_id (doc_id),
    INDEX idx_district (district_name),
    INDEX idx_village (village_name)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ======================================================
-- 8) ANNEXURE-4 (Title to Community Forest Resources)
-- ======================================================
DROP TABLE IF EXISTS annexure_4;
CREATE TABLE annexure_4 (
    id INT AUTO_INCREMENT PRIMARY KEY,
    doc_id VARCHAR(100) UNIQUE NOT NULL,
    community_name VARCHAR(255),
    category ENUM('Scheduled Tribe','Other Traditional Forest Dweller','Both'),
    village_name VARCHAR(255),
    gp_name VARCHAR(255),
    tehsil_name VARCHAR(255),
    district_name VARCHAR(255),
    state_name VARCHAR(255),
    state_id BIGINT,
    district_id BIGINT,
    tehsil_id BIGINT,
    gram_panchayat_id BIGINT,
    nature_of_rights TEXT,
    area_description TEXT,
    boundary_description TEXT,
    khasra_or_compartment_no TEXT,
    bordering_villages TEXT,
    map_details TEXT,
    evidence_summary TEXT,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_doc_id (doc_id),
    INDEX idx_district (district_name),
    INDEX idx_village (village_name)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ======================================================
-- 9) ANNEXURE-5 (Quarterly Report)
-- ======================================================
DROP TABLE IF EXISTS annexure_5;
CREATE TABLE annexure_5 (
    id INT AUTO_INCREMENT PRIMARY KEY,
    doc_id VARCHAR(100) UNIQUE NOT NULL,
    state_name VARCHAR(255),

    -- Section a) Individual Rights
    indiv_filed DECIMAL(15,2),
    indiv_accepted DECIMAL(15,2),
    indiv_rejected DECIMAL(15,2),
    indiv_pending DECIMAL(15,2),
    indiv_rejection_reasons TEXT,
    indiv_corrective_measures TEXT,
    indiv_observations TEXT,
    indiv_extent_ha DECIMAL(15,2),
    indiv_records_updation_ha DECIMAL(15,2),

    -- Section b) Community Forest Rights
    comm_filed DECIMAL(15,2),
    comm_accepted DECIMAL(15,2),
    comm_rejected DECIMAL(15,2),
    comm_pending DECIMAL(15,2),
    comm_extent_ha DECIMAL(15,2),
    comm_records_updation_ha DECIMAL(15,2),
    comm_rejection_reasons TEXT,
    comm_corrective_measures TEXT,
    comm_observations TEXT,

    -- Section c) CFR management details
    cfr_management_details TEXT,

    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,

    INDEX idx_doc_id (doc_id),
    INDEX idx_state (state_name)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS edit_tehsil (
    doc_id VARCHAR(100) PRIMARY KEY,
    form_type ENUM('A','B','C') NOT NULL,
    claim_type_name VARCHAR(10) GENERATED ALWAYS AS (
        CASE
            WHEN form_type = 'A' THEN 'IFR'
            WHEN form_type IN ('B','C') THEN 'CFR'
            ELSE 'Unknown'
        END
    ) STORED,
    claimer_name VARCHAR(255),
    -- IDs
    state_id BIGINT,
    district_id BIGINT,
    tehsil_id BIGINT,
    gram_panchayat_id BIGINT,
    -- Names
    state_name VARCHAR(255),
    district_name VARCHAR(255),
    tehsil_name VARCHAR(255),
    gp_name VARCHAR(255),
    -- Tehsil action status
    tehsil_status ENUM('approved','rejected'),
    rejection_reason TEXT,

    action_date DATETIME DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS edit_district (
    doc_id VARCHAR(100) PRIMARY KEY,
    form_type ENUM('A','B','C') NOT NULL,
    claim_type_name VARCHAR(10) AS (
        CASE
            WHEN form_type = 'A' THEN 'IFR'
            WHEN form_type IN ('B','C') THEN 'CFR'
            ELSE 'Unknown'
        END
    ) STORED,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    claimer_name VARCHAR(255),

    -- IDs
    state_id BIGINT,
    district_id BIGINT,
    tehsil_id BIGINT,
    gram_panchayat_id BIGINT,
    -- Names
    state_name VARCHAR(255),
    district_name VARCHAR(255),
    tehsil_name VARCHAR(255),
    gp_name VARCHAR(255),
    district_status ENUM('approved','rejected'), -- District decision
    rejection_reason TEXT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE TABLE IF NOT EXISTS gp_dashboard_summary (
    state_name VARCHAR(100),
    district_name VARCHAR(100),
    tehsil_name VARCHAR(100),
    gp_name VARCHAR(100),
    claim_type_name VARCHAR(10), -- IFR / CFR
    total_claims INT DEFAULT 0,
    approved_claims INT DEFAULT 0,
    rejected_claims INT DEFAULT 0,
    rejection_reason TEXT,
    last_update DATETIME,
    PRIMARY KEY (gp_name, claim_type_name)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE TABLE IF NOT EXISTS district_dashboard_summary (
    state_name VARCHAR(100),
    district_name VARCHAR(100),
    claim_type_name VARCHAR(10), -- IFR/CFR
    total_claims INT DEFAULT 0,
    approved_claims INT DEFAULT 0,
    rejected_claims INT DEFAULT 0,
    rejection_reason TEXT,
    last_update DATETIME,
    PRIMARY KEY (district_name, claim_type_name)
);
CREATE TABLE IF NOT EXISTS tehsil_dashboard_summary (
    state_name VARCHAR(100),
    district_name VARCHAR(100),
    tehsil_name VARCHAR(100),
    claim_type_name VARCHAR(10), -- IFR/CFR
    total_claims INT DEFAULT 0,
    approved_claims INT DEFAULT 0,
    rejected_claims INT DEFAULT 0,
    rejection_reason TEXT,
    last_update DATETIME,
    PRIMARY KEY (tehsil_name, claim_type_name)
);
CREATE TABLE IF NOT EXISTS state_dashboard_summary (
    state_name VARCHAR(100),
    claim_type_name VARCHAR(10), -- IFR/CFR
    total_claims INT DEFAULT 0,
    approved_claims INT DEFAULT 0,
    rejected_claims INT DEFAULT 0,
    last_update DATETIME,
    PRIMARY KEY (state_name, claim_type_name)
);

-- ======================================================
-- TRIGGERS: AUTO-GENERATE IDs FOR ALL TABLES
-- ======================================================
DELIMITER $$

-- ==============================
-- GP Dashboard Trigger (works for all claims)
-- ==============================
CREATE TRIGGER trg_claim_gp_dashboard
AFTER INSERT ON claim
FOR EACH ROW
BEGIN
    -- Insert or update the GP dashboard summary
    INSERT INTO gp_dashboard_summary
        (state_name, district_name, tehsil_name, gp_name, claim_type_name, total_claims, approved_claims, rejected_claims, rejection_reason, last_update)
    VALUES
        (NEW.state_name, NEW.district_name, NEW.tehsil_name, NEW.gram_panchayat_id, NEW.claim_type_name, 1,
         IF(NEW.status='approved',1,0),
         IF(NEW.status='rejected',1,0),
         COALESCE(NEW.rejection_reason,''),
         NEW.updated_at)
    ON DUPLICATE KEY UPDATE
        total_claims = total_claims + 1,
        approved_claims = approved_claims + IF(NEW.status='approved',1,0),
        rejected_claims = rejected_claims + IF(NEW.status='rejected',1,0),
        rejection_reason = TRIM(BOTH '; ' FROM CONCAT(COALESCE(rejection_reason,''), 
                                            CASE WHEN NEW.rejection_reason IS NOT NULL AND NEW.rejection_reason != '' 
                                                 THEN CONCAT('; ', NEW.rejection_reason) 
                                                 ELSE '' END)),
        last_update = GREATEST(last_update, NEW.updated_at);
END$$

DELIMITER ;
DELIMITER $$

CREATE TRIGGER trg_claim_district_dashboard
AFTER INSERT ON claim
FOR EACH ROW
BEGIN
    -- Insert or update dashboard summary
    INSERT INTO district_dashboard_summary (
        state_name,
        district_name,
        claim_type_name,
        total_claims,
        approved_claims,
        rejected_claims,
        rejection_reason,
        last_update
    )
    VALUES (
        NEW.state_name,
        NEW.district_name,
        NEW.claim_type_name,
        1,
        IF(NEW.status = 'approved', 1, 0),
        IF(NEW.status = 'rejected', 1, 0),
        COALESCE(NEW.rejection_reason,''),
        NEW.updated_at
    )
    ON DUPLICATE KEY UPDATE
        total_claims = total_claims + 1,
        approved_claims = approved_claims + IF(NEW.status = 'approved', 1, 0),
        rejected_claims = rejected_claims + IF(NEW.status = 'rejected', 1, 0),
        rejection_reason = TRIM(BOTH '; ' FROM CONCAT(
            COALESCE(rejection_reason, ''),
            CASE
                WHEN NEW.rejection_reason IS NOT NULL AND NEW.rejection_reason != ''
                THEN CONCAT('; ', NEW.rejection_reason)
                ELSE ''
            END
        )),
        last_update = GREATEST(last_update, NEW.updated_at);
END$$

DELIMITER ;
DELIMITER $$

CREATE TRIGGER trg_claim_tehsil_dashboard
AFTER INSERT ON claim
FOR EACH ROW
BEGIN
    INSERT INTO tehsil_dashboard_summary
        (state_name, district_name, tehsil_name, claim_type_name, total_claims, approved_claims, rejected_claims, rejection_reason, last_update)
    VALUES
        (NEW.state_name, NEW.district_name, NEW.tehsil_name, NEW.claim_type_name, 1,
         IF(NEW.status='approved',1,0),
         IF(NEW.status='rejected',1,0),
         COALESCE(NEW.rejection_reason,''),
         NEW.updated_at)
    ON DUPLICATE KEY UPDATE
        total_claims = total_claims + 1,
        approved_claims = approved_claims + IF(NEW.status='approved',1,0),
        rejected_claims = rejected_claims + IF(NEW.status='rejected',1,0),
        rejection_reason = TRIM(BOTH '; ' FROM CONCAT(COALESCE(rejection_reason,''), 
                                            CASE WHEN NEW.rejection_reason IS NOT NULL AND NEW.rejection_reason != '' 
                                                 THEN CONCAT('; ', NEW.rejection_reason) 
                                                 ELSE '' END)),
        last_update = GREATEST(last_update, NEW.updated_at);
END$$

DELIMITER ;
DELIMITER $$

CREATE TRIGGER trg_claim_state_dashboard
AFTER INSERT ON claim
FOR EACH ROW
BEGIN
    INSERT INTO state_dashboard_summary
        (state_name, claim_type_name, total_claims, approved_claims, rejected_claims, last_update)
    VALUES
        (NEW.state_name, NEW.claim_type_name, 1,
         IF(NEW.status='approved',1,0),
         IF(NEW.status='rejected',1,0),
         NEW.updated_at)
    ON DUPLICATE KEY UPDATE
        total_claims = total_claims + 1,
        approved_claims = approved_claims + IF(NEW.status='approved',1,0),
        rejected_claims = rejected_claims + IF(NEW.status='rejected',1,0),
        last_update = GREATEST(last_update, NEW.updated_at);
END$$

DELIMITER ;
DELIMITER $$

-- Trigger for new approved claims
CREATE TRIGGER after_claim_insert
AFTER INSERT ON claim
FOR EACH ROW
BEGIN
    -- Only insert into edit_tehsil if the new claim is approved and not already present
    IF NEW.status = 'approved' AND
       NOT EXISTS (SELECT 1 FROM edit_tehsil WHERE doc_id = NEW.doc_id) THEN
       
       INSERT INTO edit_tehsil (
           doc_id,
           form_type,
           claimer_name,
           state_id,
           district_id,
           tehsil_id,
           gram_panchayat_id,
           state_name,
           district_name,
           tehsil_name,
           gp_name,
           tehsil_status
       )
       VALUES (
           NEW.doc_id,
           NEW.form_type,
           NEW.claimer_name,
           NEW.state_id,
           NEW.district_id,
           NEW.tehsil_id,
           NEW.gram_panchayat_id,
           NEW.state_name,
           NEW.district_name,
           NEW.tehsil_name,
           NEW.gp_name,
           NULL -- Tehsil status starts empty
       );
    END IF;
END$$

DELIMITER ;
DELIMITER $$

CREATE TRIGGER after_tehsil_approved
AFTER UPDATE ON edit_tehsil
FOR EACH ROW
BEGIN
    -- Only insert if Tehsil approves and claim not already in district table
    IF NEW.tehsil_status = 'approved' AND
       NOT EXISTS (SELECT 1 FROM edit_district WHERE doc_id = NEW.doc_id) THEN
       
       INSERT INTO edit_district (
           doc_id, form_type, claimer_name,
           state_id, district_id, tehsil_id, gram_panchayat_id,
           state_name, district_name, tehsil_name, gp_name
       )
       VALUES (
           NEW.doc_id, NEW.form_type, NEW.claimer_name,
           NEW.state_id, NEW.district_id, NEW.tehsil_id, NEW.gram_panchayat_id,
           NEW.state_name, NEW.district_name, NEW.tehsil_name, NEW.gp_name
       );
    END IF;
END$$

DELIMITER ;
DELIMITER $$

-- ===== FORM A TRIGGER =====
DROP TRIGGER IF EXISTS trg_form_a_generate_ids$$

CREATE TRIGGER trg_form_a_generate_ids
BEFORE INSERT ON claim_form_a
FOR EACH ROW
BEGIN
    IF NEW.state_id IS NULL THEN
        SET NEW.state_id = COALESCE(
            (SELECT state_id FROM claim_form_a WHERE state_name = NEW.state_name LIMIT 1),
            (SELECT COALESCE(MAX(state_id),0)+1 FROM claim_form_a)
        );
    END IF;
    IF NEW.district_id IS NULL THEN
        SET NEW.district_id = COALESCE(
            (SELECT district_id FROM claim_form_a WHERE district_name = NEW.district_name AND state_name = NEW.state_name LIMIT 1),
            (SELECT COALESCE(MAX(district_id),0)+1 FROM claim_form_a)
        );
    END IF;
    IF NEW.tehsil_id IS NULL THEN
        SET NEW.tehsil_id = COALESCE(
            (SELECT tehsil_id FROM claim_form_a WHERE tehsil_name = NEW.tehsil_name AND district_name = NEW.district_name AND state_name = NEW.state_name LIMIT 1),
            (SELECT COALESCE(MAX(tehsil_id),0)+1 FROM claim_form_a)
        );
    END IF;
    IF NEW.gram_panchayat_id IS NULL THEN
        SET NEW.gram_panchayat_id = COALESCE(
            (SELECT gram_panchayat_id FROM claim_form_a WHERE gp_name = NEW.gp_name AND tehsil_name = NEW.tehsil_name AND district_name = NEW.district_name AND state_name = NEW.state_name LIMIT 1),
            (SELECT COALESCE(MAX(gram_panchayat_id),0)+1 FROM claim_form_a)
        );
    END IF;
END$$

-- ===== FORM B TRIGGER =====
DROP TRIGGER IF EXISTS trg_form_b_generate_ids$$

CREATE TRIGGER trg_form_b_generate_ids
BEFORE INSERT ON claim_form_b
FOR EACH ROW
BEGIN
    IF NEW.state_id IS NULL THEN
        SET NEW.state_id = COALESCE(
            (SELECT state_id FROM claim_form_b WHERE state_name = NEW.state_name LIMIT 1),
            (SELECT COALESCE(MAX(state_id),0)+1 FROM claim_form_b)
        );
    END IF;
    IF NEW.district_id IS NULL THEN
        SET NEW.district_id = COALESCE(
            (SELECT district_id FROM claim_form_b WHERE district_name = NEW.district_name AND state_name = NEW.state_name LIMIT 1),
            (SELECT COALESCE(MAX(district_id),0)+1 FROM claim_form_b)
        );
    END IF;
    IF NEW.tehsil_id IS NULL THEN
        SET NEW.tehsil_id = COALESCE(
            (SELECT tehsil_id FROM claim_form_b WHERE tehsil_name = NEW.tehsil_name AND district_name = NEW.district_name AND state_name = NEW.state_name LIMIT 1),
            (SELECT COALESCE(MAX(tehsil_id),0)+1 FROM claim_form_b)
        );
    END IF;
    IF NEW.gram_panchayat_id IS NULL THEN
        SET NEW.gram_panchayat_id = COALESCE(
            (SELECT gram_panchayat_id FROM claim_form_b WHERE gp_name = NEW.gp_name AND tehsil_name = NEW.tehsil_name AND district_name = NEW.district_name AND state_name = NEW.state_name LIMIT 1),
            (SELECT COALESCE(MAX(gram_panchayat_id),0)+1 FROM claim_form_b)
        );
    END IF;
END$$

-- ===== FORM C TRIGGER =====
DROP TRIGGER IF EXISTS trg_form_c_generate_ids$$

CREATE TRIGGER trg_form_c_generate_ids
BEFORE INSERT ON claim_form_c
FOR EACH ROW
BEGIN
    IF NEW.state_id IS NULL THEN
        SET NEW.state_id = COALESCE(
            (SELECT state_id FROM claim_form_c WHERE state_name = NEW.state_name LIMIT 1),
            (SELECT COALESCE(MAX(state_id),0)+1 FROM claim_form_c)
        );
    END IF;
    IF NEW.district_id IS NULL THEN
        SET NEW.district_id = COALESCE(
            (SELECT district_id FROM claim_form_c WHERE district_name = NEW.district_name AND state_name = NEW.state_name LIMIT 1),
            (SELECT COALESCE(MAX(district_id),0)+1 FROM claim_form_c)
        );
    END IF;
    IF NEW.tehsil_id IS NULL THEN
        SET NEW.tehsil_id = COALESCE(
            (SELECT tehsil_id FROM claim_form_c WHERE tehsil_name = NEW.tehsil_name AND district_name = NEW.district_name AND state_name = NEW.state_name LIMIT 1),
            (SELECT COALESCE(MAX(tehsil_id),0)+1 FROM claim_form_c)
        );
    END IF;
    IF NEW.gram_panchayat_id IS NULL THEN
        SET NEW.gram_panchayat_id = COALESCE(
            (SELECT gram_panchayat_id FROM claim_form_c WHERE gp_name = NEW.gp_name AND tehsil_name = NEW.tehsil_name AND district_name = NEW.district_name AND state_name = NEW.state_name LIMIT 1),
            (SELECT COALESCE(MAX(gram_panchayat_id),0)+1 FROM claim_form_c)
        );
    END IF;
END$$

DROP TRIGGER IF EXISTS trg_annexure_2_ids$$
CREATE TRIGGER trg_annexure_2_ids
BEFORE INSERT ON annexure_2
FOR EACH ROW
BEGIN
    IF NEW.state_id IS NULL THEN
        SET NEW.state_id = COALESCE((SELECT state_id FROM annexure_2 WHERE state_name = NEW.state_name LIMIT 1),(SELECT COALESCE(MAX(state_id),0)+1 FROM annexure_2));
    END IF;
    IF NEW.district_id IS NULL THEN
        SET NEW.district_id = COALESCE((SELECT district_id FROM annexure_2 WHERE district_name = NEW.district_name AND state_name = NEW.state_name LIMIT 1),(SELECT COALESCE(MAX(district_id),0)+1 FROM annexure_2));
    END IF;
    IF NEW.tehsil_id IS NULL THEN
        SET NEW.tehsil_id = COALESCE((SELECT tehsil_id FROM annexure_2 WHERE tehsil_name = NEW.tehsil_name AND district_name = NEW.district_name LIMIT 1),(SELECT COALESCE(MAX(tehsil_id),0)+1 FROM annexure_2));
    END IF;
    IF NEW.gram_panchayat_id IS NULL THEN
        SET NEW.gram_panchayat_id = COALESCE((SELECT gram_panchayat_id FROM annexure_2 WHERE gp_name = NEW.gp_name AND tehsil_name = NEW.tehsil_name LIMIT 1),(SELECT COALESCE(MAX(gram_panchayat_id),0)+1 FROM annexure_2));
    END IF;
END$$

DROP TRIGGER IF EXISTS trg_annexure_3_ids$$
CREATE TRIGGER trg_annexure_3_ids
BEFORE INSERT ON annexure_3
FOR EACH ROW
BEGIN
    IF NEW.state_id IS NULL THEN
        SET NEW.state_id = COALESCE((SELECT state_id FROM annexure_3 WHERE state_name = NEW.state_name LIMIT 1),(SELECT COALESCE(MAX(state_id),0)+1 FROM annexure_3));
    END IF;
    IF NEW.district_id IS NULL THEN
        SET NEW.district_id = COALESCE((SELECT district_id FROM annexure_3 WHERE district_name = NEW.district_name AND state_name = NEW.state_name LIMIT 1),(SELECT COALESCE(MAX(district_id),0)+1 FROM annexure_3));
    END IF;
    IF NEW.tehsil_id IS NULL THEN
        SET NEW.tehsil_id = COALESCE((SELECT tehsil_id FROM annexure_3 WHERE tehsil_name = NEW.tehsil_name AND district_name = NEW.district_name LIMIT 1),(SELECT COALESCE(MAX(tehsil_id),0)+1 FROM annexure_3));
    END IF;
    IF NEW.gram_panchayat_id IS NULL THEN
        SET NEW.gram_panchayat_id = COALESCE((SELECT gram_panchayat_id FROM annexure_3 WHERE gp_name = NEW.gp_name AND tehsil_name = NEW.tehsil_name LIMIT 1),(SELECT COALESCE(MAX(gram_panchayat_id),0)+1 FROM annexure_3));
    END IF;
END$$

DROP TRIGGER IF EXISTS trg_annexure_4_ids$$
CREATE TRIGGER trg_annexure_4_ids
BEFORE INSERT ON annexure_4
FOR EACH ROW
BEGIN
    IF NEW.state_id IS NULL THEN
        SET NEW.state_id = COALESCE((SELECT state_id FROM annexure_4 WHERE state_name = NEW.state_name LIMIT 1),(SELECT COALESCE(MAX(state_id),0)+1 FROM annexure_4));
    END IF;
    IF NEW.district_id IS NULL THEN
        SET NEW.district_id = COALESCE((SELECT district_id FROM annexure_4 WHERE district_name = NEW.district_name AND state_name = NEW.state_name LIMIT 1),(SELECT COALESCE(MAX(district_id),0)+1 FROM annexure_4));
    END IF;
    IF NEW.tehsil_id IS NULL THEN
        SET NEW.tehsil_id = COALESCE((SELECT tehsil_id FROM annexure_4 WHERE tehsil_name = NEW.tehsil_name AND district_name = NEW.district_name LIMIT 1),(SELECT COALESCE(MAX(tehsil_id),0)+1 FROM annexure_4));
    END IF;
    IF NEW.gram_panchayat_id IS NULL THEN
        SET NEW.gram_panchayat_id = COALESCE((SELECT gram_panchayat_id FROM annexure_4 WHERE gp_name = NEW.gp_name AND tehsil_name = NEW.tehsil_name LIMIT 1),(SELECT COALESCE(MAX(gram_panchayat_id),0)+1 FROM annexure_4));
    END IF;
END$$
-- Annexure 5 does not use location IDs; no ID trigger required
DELIMITER ;

-- ======================================================
-- TRIGGERS: INSERT TO CLAIM TABLE ON STATUS UPDATE
-- ======================================================

DELIMITER $$

-- ===== FORM A TO CLAIM =====
DROP TRIGGER IF EXISTS trg_form_a_insert_claim$$

CREATE TRIGGER trg_form_a_insert_claim
AFTER UPDATE ON claim_form_a
FOR EACH ROW
BEGIN
    IF NEW.status IS NOT NULL THEN
        INSERT INTO claim (
            doc_id, form_type, claimer_name,
            state_id, district_id, tehsil_id, gram_panchayat_id,
            state_name, district_name, tehsil_name, gp_name,
            status, rejection_reason
        ) VALUES (
            NEW.doc_id, 'A', NEW.claimer_name,
            NEW.state_id, NEW.district_id, NEW.tehsil_id, NEW.gram_panchayat_id,
            NEW.state_name, NEW.district_name, NEW.tehsil_name, NEW.gp_name,
            NEW.status, NEW.rejection_reason
        )
        ON DUPLICATE KEY UPDATE
            claimer_name = NEW.claimer_name,
            state_id = NEW.state_id, district_id = NEW.district_id,
            tehsil_id = NEW.tehsil_id, gram_panchayat_id = NEW.gram_panchayat_id,
            state_name = NEW.state_name, district_name = NEW.district_name,
            tehsil_name = NEW.tehsil_name, gp_name = NEW.gp_name,
            status = NEW.status, rejection_reason = NEW.rejection_reason,
            updated_at = NOW();
    END IF;
END$$

-- ===== FORM B TO CLAIM =====
DROP TRIGGER IF EXISTS trg_form_b_insert_claim$$

CREATE TRIGGER trg_form_b_insert_claim
AFTER UPDATE ON claim_form_b
FOR EACH ROW
BEGIN
    IF NEW.status IS NOT NULL THEN
        INSERT INTO claim (
            doc_id, form_type, claimer_name,
            state_id, district_id, tehsil_id, gram_panchayat_id,
            state_name, district_name, tehsil_name, gp_name,
            status, rejection_reason
        ) VALUES (
            NEW.doc_id, 'B', NEW.claimer_name,
            NEW.state_id, NEW.district_id, NEW.tehsil_id, NEW.gram_panchayat_id,
            NEW.state_name, NEW.district_name, NEW.tehsil_name, NEW.gp_name,
            NEW.status, NEW.rejection_reason
        )
        ON DUPLICATE KEY UPDATE
            claimer_name = NEW.claimer_name,
            state_id = NEW.state_id, district_id = NEW.district_id,
            tehsil_id = NEW.tehsil_id, gram_panchayat_id = NEW.gram_panchayat_id,
            state_name = NEW.state_name, district_name = NEW.district_name,
            tehsil_name = NEW.tehsil_name, gp_name = NEW.gp_name,
            status = NEW.status, rejection_reason = NEW.rejection_reason,
            updated_at = NOW();
    END IF;
END$$

-- ===== FORM C TO CLAIM =====
DROP TRIGGER IF EXISTS trg_form_c_insert_claim$$

CREATE TRIGGER trg_form_c_insert_claim
AFTER UPDATE ON claim_form_c
FOR EACH ROW
BEGIN
    IF NEW.status IS NOT NULL THEN
        INSERT INTO claim (
            doc_id, form_type, claimer_name,
            state_id, district_id, tehsil_id, gram_panchayat_id,
            state_name, district_name, tehsil_name, gp_name,
            status, rejection_reason
        ) VALUES (
            NEW.doc_id, 'C', NEW.claimer_name,
            NEW.state_id, NEW.district_id, NEW.tehsil_id, NEW.gram_panchayat_id,
            NEW.state_name, NEW.district_name, NEW.tehsil_name, NEW.gp_name,
            NEW.status, NEW.rejection_reason
        )
        ON DUPLICATE KEY UPDATE
            claimer_name = NEW.claimer_name,
            state_id = NEW.state_id, district_id = NEW.district_id,
            tehsil_id = NEW.tehsil_id, gram_panchayat_id = NEW.gram_panchayat_id,
            state_name = NEW.state_name, district_name = NEW.district_name,
            tehsil_name = NEW.tehsil_name, gp_name = NEW.gp_name,
            status = NEW.status, rejection_reason = NEW.rejection_reason,
            updated_at = NOW();
    END IF;
END$$

DELIMITER ;

DELIMITER $$

-- ======================================================
-- Annexure-2 → FRA_CLAIM_MASTER
-- ======================================================
DROP TRIGGER IF EXISTS trg_annexure_2_to_claim_master $$
CREATE TRIGGER trg_annexure_2_to_claim_master
AFTER INSERT ON annexure_2
FOR EACH ROW
BEGIN
    INSERT INTO fra_claim_master (
        doc_id,
        annexure_type,
        community_name,
        state_id, state_name,
        district_id, district_name,
        tehsil_id, tehsil_name,
        gram_panchayat_id, gp_name,
        area,
        khasra_or_compartment_no,
        boundary_description,
        evidence_summary,
        created_at,
        updated_at
    )
    VALUES (
        NEW.doc_id,
        'Annexure-2',
        NEW.community_name,
        NEW.state_id, NEW.state_name,
        NEW.district_id, NEW.district_name,
        NEW.tehsil_id, NEW.tehsil_name,
        NEW.gram_panchayat_id, NEW.gp_name,
        NEW.area,
        NEW.resource_details,
        NEW.nature_of_rights,
        NEW.evidence_summary,
        NOW(),
        NOW()
    )
    ON DUPLICATE KEY UPDATE
        annexure_type = 'Annexure-2',
        community_name = NEW.community_name,
        state_id = NEW.state_id,
        state_name = NEW.state_name,
        district_id = NEW.district_id,
        district_name = NEW.district_name,
        tehsil_id = NEW.tehsil_id,
        tehsil_name = NEW.tehsil_name,
        gram_panchayat_id = NEW.gram_panchayat_id,
        gp_name = NEW.gp_name,
        area = NEW.area,
        khasra_or_compartment_no = NEW.resource_details,
        boundary_description = NEW.nature_of_rights,
        evidence_summary = NEW.evidence_summary,
        updated_at = NOW();
END$$


-- ======================================================
-- Annexure-3 → FRA_CLAIM_MASTER
-- ======================================================
DROP TRIGGER IF EXISTS trg_annexure_3_to_claim_master $$
CREATE TRIGGER trg_annexure_3_to_claim_master
AFTER INSERT ON annexure_3
FOR EACH ROW
BEGIN
    INSERT INTO fra_claim_master (
        doc_id,
        annexure_type,
        community_name,
        state_id, state_name,
        district_id, district_name,
        tehsil_id, tehsil_name,
        gram_panchayat_id, gp_name,
        area,
        khasra_or_compartment_no,
        boundary_description,
        evidence_summary,
        created_at,
        updated_at
    )
    VALUES (
        NEW.doc_id,
        'Annexure-3',
        NEW.community_name,
        NEW.state_id, NEW.state_name,
        NEW.district_id, NEW.district_name,
        NEW.tehsil_id, NEW.tehsil_name,
        NEW.gram_panchayat_id, NEW.gp_name,
        NULL,
        NEW.khasra_or_compartment_no,
        NEW.area_description,
        NEW.evidence_summary,
        NOW(),
        NOW()
    )
    ON DUPLICATE KEY UPDATE
        annexure_type = 'Annexure-3',
        community_name = NEW.community_name,
        state_id = NEW.state_id,
        state_name = NEW.state_name,
        district_id = NEW.district_id,
        district_name = NEW.district_name,
        tehsil_id = NEW.tehsil_id,
        tehsil_name = NEW.tehsil_name,
        gram_panchayat_id = NEW.gram_panchayat_id,
        gp_name = NEW.gp_name,
        area = NULL,
        khasra_or_compartment_no = NEW.khasra_or_compartment_no,
        boundary_description = NEW.area_description,
        evidence_summary = NEW.evidence_summary,
        updated_at = NOW();
END$$


-- ======================================================
-- Annexure-4 → FRA_CLAIM_MASTER
-- ======================================================
DROP TRIGGER IF EXISTS trg_annexure_4_to_claim_master $$
CREATE TRIGGER trg_annexure_4_to_claim_master
AFTER INSERT ON annexure_4
FOR EACH ROW
BEGIN
    INSERT INTO fra_claim_master (
        doc_id,
        annexure_type,
        community_name,
        state_id, state_name,
        district_id, district_name,
        tehsil_id, tehsil_name,
        gram_panchayat_id, gp_name,
        area,
        khasra_or_compartment_no,
        boundary_description,
        evidence_summary,
        created_at,
        updated_at
    )
    VALUES (
        NEW.doc_id,
        'Annexure-4',
        NEW.community_name,
        NEW.state_id, NEW.state_name,
        NEW.district_id, NEW.district_name,
        NEW.tehsil_id, NEW.tehsil_name,
        NEW.gram_panchayat_id, NEW.gp_name,
        NULL,
        NEW.khasra_or_compartment_no,
        NEW.boundary_description,
        NEW.evidence_summary,
        NOW(),
        NOW()
    )
    ON DUPLICATE KEY UPDATE
        annexure_type = 'Annexure-4',
        community_name = NEW.community_name,
        state_id = NEW.state_id,
        state_name = NEW.state_name,
        district_id = NEW.district_id,
        district_name = NEW.district_name,
        tehsil_id = NEW.tehsil_id,
        tehsil_name = NEW.tehsil_name,
        gram_panchayat_id = NEW.gram_panchayat_id,
        gp_name = NEW.gp_name,
        area = NULL,
        khasra_or_compartment_no = NEW.khasra_or_compartment_no,
        boundary_description = NEW.boundary_description,
        evidence_summary = NEW.evidence_summary,
        updated_at = NOW();
END$$

DELIMITER ;



-- ======================================================
-- VIEWS FOR REPORTING
-- ======================================================

CREATE OR REPLACE VIEW vw_approved_claims AS
SELECT doc_id, form_type, claim_type_name, claimer_name,
       state_name, district_name, tehsil_name, gp_name,
       created_at, updated_at
FROM claim WHERE status = 'approved' ORDER BY updated_at DESC;

CREATE OR REPLACE VIEW vw_rejected_claims AS
SELECT doc_id, form_type, claim_type_name, claimer_name,
       state_name, district_name, rejection_reason, updated_at
FROM claim WHERE status = 'rejected' ORDER BY updated_at DESC;

CREATE OR REPLACE VIEW vw_claims_by_district AS
SELECT state_name, district_name, form_type, claim_type_name,
       status, COUNT(*) as total_claims
FROM claim
GROUP BY state_name, district_name, form_type, claim_type_name, status
ORDER BY state_name, district_name;

CREATE OR REPLACE VIEW vw_all_annexures AS
SELECT doc_id,'Annexure-2' as annexure_type,community_name,village_name,gp_name,tehsil_name,district_name,state_name,category,created_at FROM annexure_2
UNION ALL
SELECT doc_id,'Annexure-3' as annexure_type,community_name,village_name,gp_name,tehsil_name,district_name,state_name,category,created_at FROM annexure_3
UNION ALL
SELECT doc_id,'Annexure-4' as annexure_type,community_name,village_name,gp_name,tehsil_name,district_name,state_name,NULL as category,created_at FROM annexure_4
UNION ALL
SELECT doc_id,'Annexure-5' as annexure_type,NULL,NULL,NULL,NULL,NULL,state_name,NULL,created_at FROM annexure_5
ORDER BY created_at DESC;

-- ======================================================
-- VERIFICATION AND SUMMARY
-- ======================================================

SELECT 'Complete FRA Database Schema Created Successfully!' as Status;

SELECT TABLE_NAME, TABLE_ROWS, CREATE_TIME
FROM information_schema.TABLES
WHERE TABLE_SCHEMA = 'fra'
ORDER BY TABLE_NAME;

SELECT TRIGGER_NAME, EVENT_MANIPULATION, EVENT_OBJECT_TABLE
FROM information_schema.TRIGGERS
WHERE TRIGGER_SCHEMA = 'fra'
ORDER BY EVENT_OBJECT_TABLE, TRIGGER_NAME;

SELECT TABLE_NAME as View_Name
FROM information_schema.VIEWS
WHERE TABLE_SCHEMA = 'fra'
ORDER BY TABLE_NAME;