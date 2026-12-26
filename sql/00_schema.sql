-- SQLite and MySQL 8. Load once into an empty database with build.py.
-- Keep source identifiers as strings so leading zeroes survive.
CREATE TABLE beneficiaries (
    member_id CHAR(16) PRIMARY KEY NOT NULL,
    age_band VARCHAR(10) NOT NULL
);
CREATE TABLE providers (
    provider_id VARCHAR(12) PRIMARY KEY NOT NULL
);
CREATE TABLE diagnoses (
    dx_code VARCHAR(12) PRIMARY KEY NOT NULL
);
CREATE TABLE claims (
    claim_id VARCHAR(20) PRIMARY KEY NOT NULL,
    member_id CHAR(16) NOT NULL,
    provider_id VARCHAR(12) NOT NULL,
    care_type VARCHAR(12) NOT NULL CHECK(care_type IN ('Inpatient','Outpatient')),
    start_date DATE NOT NULL,
    end_date DATE NOT NULL,
    paid_cents BIGINT NOT NULL,
    CHECK(start_date <= end_date),
    FOREIGN KEY(member_id) REFERENCES beneficiaries(member_id),
    FOREIGN KEY(provider_id) REFERENCES providers(provider_id)
);
CREATE INDEX idx_member ON claims(member_id);
CREATE INDEX idx_provider ON claims(provider_id);
CREATE INDEX idx_date_type ON claims(start_date,care_type);
CREATE TABLE claim_diagnoses (
    claim_id VARCHAR(20) NOT NULL,
    slot SMALLINT NOT NULL CHECK(slot BETWEEN 1 AND 10),
    dx_code VARCHAR(12) NOT NULL,
    PRIMARY KEY (claim_id,slot),
    FOREIGN KEY (claim_id) REFERENCES claims(claim_id),
    FOREIGN KEY (dx_code) REFERENCES diagnoses(dx_code)
);
CREATE INDEX idx_dx ON claim_diagnoses(dx_code);
-- Each claim must contribute its payment once, including claims missing slot 1.
CREATE VIEW claim_facts AS
SELECT c.*, SUBSTR(c.start_date,1,7) AS service_month, b.age_band,
       COALESCE(d.dx_code,'Unknown') AS primary_dx
FROM claims c
JOIN beneficiaries b ON b.member_id=c.member_id
LEFT JOIN claim_diagnoses d ON d.claim_id=c.claim_id AND d.slot=1;
