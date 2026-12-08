-- || Database: PostgreSQL || --

-- 1. USERS
CREATE TABLE IF NOT EXISTS users (
    user_id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    username VARCHAR(50) UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    full_name VARCHAR(100) NOT NULL,
    email VARCHAR(100) UNIQUE,
    role VARCHAR(20) NOT NULL
        CHECK (role IN ('ADMIN', 'STAFF')),
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
);

-- 2. CUSTOMERS
CREATE TABLE IF NOT EXISTS customers (
    customer_id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    full_name VARCHAR(100) NOT NULL,
    phone VARCHAR(15) NOT NULL,
    email VARCHAR(100),
    address TEXT,
    city VARCHAR(60),
    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
);

-- 3. VEHICLES
CREATE TABLE IF NOT EXISTS vehicles (
    vehicle_id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    customer_id INTEGER NOT NULL
        REFERENCES customers(customer_id) ON DELETE RESTRICT,

    registration_number VARCHAR(20) UNIQUE NOT NULL,
    make VARCHAR(50) NOT NULL,
    model VARCHAR(50) NOT NULL,
    manufacturing_year INTEGER,
    fuel_type VARCHAR(20)
        CHECK (fuel_type IN (
            'PETROL', 'DIESEL', 'CNG', 'ELECTRIC', 'HYBRID', 'OTHER'
        )),
    color VARCHAR(30),
    chassis_number VARCHAR(50) UNIQUE,
    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
);

-- 4. MECHANICS
CREATE TABLE IF NOT EXISTS mechanics (
    mechanic_id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    user_id INTEGER UNIQUE
        REFERENCES users(user_id) ON DELETE SET NULL,

    full_name VARCHAR(100) NOT NULL,
    phone VARCHAR(15) NOT NULL,
    specialization VARCHAR(100),
    experience_years INTEGER DEFAULT 0
        CHECK (experience_years >= 0),

    is_available BOOLEAN DEFAULT TRUE,
    joining_date DATE DEFAULT CURRENT_DATE,
    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
);

-- 5. JOB CARDS
CREATE TABLE IF NOT EXISTS job_cards (
    job_id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,

    vehicle_id INTEGER NOT NULL
        REFERENCES vehicles(vehicle_id) ON DELETE RESTRICT,

    created_by INTEGER
        REFERENCES users(user_id) ON DELETE SET NULL,

    job_number VARCHAR(30) UNIQUE NOT NULL,
    customer_complaint TEXT NOT NULL,
    service_type VARCHAR(50),

    odometer_reading INTEGER
        CHECK (odometer_reading >= 0),

    job_status VARCHAR(25) DEFAULT 'OPEN'
        CHECK (job_status IN (
            'OPEN',
            'INSPECTION',
            'ESTIMATE_PENDING',
            'AWAITING_APPROVAL',
            'APPROVED',
            'WAITING_FOR_PARTS',
            'IN_PROGRESS',
            'COMPLETED',
            'CLOSED',
            'CANCELLED'
        )),

    check_in_date TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    expected_delivery_date DATE,
    actual_delivery_date TIMESTAMPTZ,

    notes TEXT,
    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
);

-- 6. INSPECTIONS
CREATE TABLE IF NOT EXISTS inspections (
    inspection_id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,

    job_id INTEGER NOT NULL
        REFERENCES job_cards(job_id) ON DELETE CASCADE,

    inspected_by INTEGER
        REFERENCES mechanics(mechanic_id) ON DELETE SET NULL,

    engine_condition TEXT,
    brake_condition TEXT,
    tyre_condition TEXT,
    battery_condition TEXT,
    oil_condition TEXT,
    electrical_condition TEXT,

    additional_findings TEXT,
    recommended_repairs TEXT,

    inspection_date TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    remarks TEXT
);

-- 7. REPAIR ESTIMATES
CREATE TABLE IF NOT EXISTS repair_estimates (
    estimate_id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,

    job_id INTEGER NOT NULL
        REFERENCES job_cards(job_id) ON DELETE CASCADE,

    estimate_number VARCHAR(30) UNIQUE NOT NULL,

    labour_cost NUMERIC(12,2) DEFAULT 0
        CHECK (labour_cost >= 0),

    parts_cost NUMERIC(12,2) DEFAULT 0
        CHECK (parts_cost >= 0),

    other_charges NUMERIC(12,2) DEFAULT 0
        CHECK (other_charges >= 0),

    tax_amount NUMERIC(12,2) DEFAULT 0
        CHECK (tax_amount >= 0),

    total_estimated_cost NUMERIC(12,2) NOT NULL
        CHECK (total_estimated_cost >= 0),

    estimate_status VARCHAR(20) DEFAULT 'DRAFT'
        CHECK (estimate_status IN (
            'DRAFT', 'SENT', 'APPROVED', 'REJECTED', 'REVISED'
        )),

    prepared_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    valid_until DATE,
    notes TEXT
);

-- 8. APPROVALS
CREATE TABLE IF NOT EXISTS approvals (
    approval_id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,

    estimate_id INTEGER NOT NULL
        REFERENCES repair_estimates(estimate_id) ON DELETE RESTRICT,

    decision VARCHAR(15) NOT NULL
        CHECK (decision IN ('APPROVED', 'REJECTED')),

    customer_remarks TEXT,
    approved_amount NUMERIC(12,2)
        CHECK (approved_amount >= 0),

    decision_date TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
);

-- 9. JOB ASSIGNMENTS
CREATE TABLE IF NOT EXISTS job_assignments (
    assignment_id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,

    job_id INTEGER NOT NULL
        REFERENCES job_cards(job_id) ON DELETE CASCADE,

    mechanic_id INTEGER NOT NULL
        REFERENCES mechanics(mechanic_id) ON DELETE RESTRICT,

    assigned_by INTEGER
        REFERENCES users(user_id) ON DELETE SET NULL,

    assigned_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    started_at TIMESTAMPTZ,
    completed_at TIMESTAMPTZ,

    assignment_status VARCHAR(20) DEFAULT 'ASSIGNED'
        CHECK (assignment_status IN (
            'ASSIGNED', 'IN_PROGRESS', 'COMPLETED', 'CANCELLED'
        )),

    remarks TEXT
);

-- 10. PARTS
CREATE TABLE IF NOT EXISTS parts (
    part_id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,

    part_name VARCHAR(100) NOT NULL,
    part_code VARCHAR(40) UNIQUE NOT NULL,
    category VARCHAR(60),

    description TEXT,
    unit_price NUMERIC(12,2) NOT NULL
        CHECK (unit_price >= 0),

    stock_quantity INTEGER DEFAULT 0
        CHECK (stock_quantity >= 0),

    minimum_stock INTEGER DEFAULT 5
        CHECK (minimum_stock >= 0),

    supplier_name VARCHAR(100),
    updated_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
);

-- 11. PARTS USED
CREATE TABLE IF NOT EXISTS parts_used (
    usage_id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,

    job_id INTEGER NOT NULL
        REFERENCES job_cards(job_id) ON DELETE RESTRICT,

    part_id INTEGER NOT NULL
        REFERENCES parts(part_id) ON DELETE RESTRICT,

    quantity INTEGER NOT NULL
        CHECK (quantity > 0),

    unit_price NUMERIC(12,2) NOT NULL
        CHECK (unit_price >= 0),

    total_price NUMERIC(12,2) NOT NULL
        CHECK (total_price >= 0),

    used_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    remarks TEXT
);

-- 12. STOCK MOVEMENTS
CREATE TABLE IF NOT EXISTS stock_movements (
    movement_id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,

    part_id INTEGER NOT NULL
        REFERENCES parts(part_id) ON DELETE RESTRICT,

    movement_type VARCHAR(10) NOT NULL
        CHECK (movement_type IN ('IN', 'OUT', 'ADJUSTMENT')),

    quantity INTEGER NOT NULL
        CHECK (quantity > 0),

    reference_type VARCHAR(30),
    reference_id INTEGER,

    movement_date TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    remarks TEXT,

    performed_by INTEGER
        REFERENCES users(user_id) ON DELETE SET NULL
);

-- 13. INVOICES
CREATE TABLE IF NOT EXISTS invoices (
    invoice_id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,

    job_id INTEGER NOT NULL UNIQUE
        REFERENCES job_cards(job_id) ON DELETE RESTRICT,

    invoice_number VARCHAR(30) UNIQUE NOT NULL,

    labour_cost NUMERIC(12,2) DEFAULT 0
        CHECK (labour_cost >= 0),

    parts_cost NUMERIC(12,2) DEFAULT 0
        CHECK (parts_cost >= 0),

    other_charges NUMERIC(12,2) DEFAULT 0
        CHECK (other_charges >= 0),

    tax_amount NUMERIC(12,2) DEFAULT 0
        CHECK (tax_amount >= 0),

    discount NUMERIC(12,2) DEFAULT 0
        CHECK (discount >= 0),

    grand_total NUMERIC(12,2) NOT NULL
        CHECK (grand_total >= 0),

    payment_status VARCHAR(20) DEFAULT 'UNPAID'
        CHECK (payment_status IN (
            'UNPAID', 'PARTIALLY_PAID', 'PAID', 'REFUNDED'
        )),

    invoice_date TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    due_date DATE,
    notes TEXT
);

-- 14. PAYMENTS
CREATE TABLE IF NOT EXISTS payments (
    payment_id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,

    invoice_id INTEGER NOT NULL
        REFERENCES invoices(invoice_id) ON DELETE RESTRICT,

    amount NUMERIC(12,2) NOT NULL
        CHECK (amount > 0),

    payment_method VARCHAR(20) NOT NULL
        CHECK (payment_method IN (
            'CASH', 'UPI', 'CARD', 'BANK_TRANSFER', 'OTHER'
        )),

    transaction_reference VARCHAR(100),
    payment_date TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,

    payment_status VARCHAR(15) DEFAULT 'SUCCESS'
        CHECK (payment_status IN (
            'SUCCESS', 'PENDING', 'FAILED', 'REFUNDED'
        )),

    received_by INTEGER
        REFERENCES users(user_id) ON DELETE SET NULL,

    remarks TEXT
);


CREATE OR REPLACE FUNCTION deduct_used_part_stock()
RETURNS TRIGGER AS $$
BEGIN

    UPDATE parts
    SET stock_quantity = stock_quantity - NEW.quantity,
        updated_at = CURRENT_TIMESTAMP
    WHERE part_id = NEW.part_id
      AND stock_quantity >= NEW.quantity;

    IF NOT FOUND THEN
        RAISE EXCEPTION
            'Insufficient stock for part ID %', NEW.part_id;
    END IF;

    INSERT INTO stock_movements (
        part_id,
        movement_type,
        quantity,
        reference_type,
        reference_id,
        remarks
    )
    VALUES (
        NEW.part_id,
        'OUT',
        NEW.quantity,
        'PART_USAGE',
        NEW.usage_id,
        'Stock deducted for job ID ' || NEW.job_id
    );

    RETURN NEW;
END;
$$ LANGUAGE plpgsql;


DROP TRIGGER IF EXISTS trg_deduct_used_part_stock
ON parts_used;

CREATE TRIGGER trg_deduct_used_part_stock
AFTER INSERT ON parts_used
FOR EACH ROW
EXECUTE FUNCTION deduct_used_part_stock();

CREATE INDEX IF NOT EXISTS idx_customers_phone
ON customers(phone);

CREATE INDEX IF NOT EXISTS idx_vehicles_customer
ON vehicles(customer_id);

CREATE INDEX IF NOT EXISTS idx_job_cards_vehicle
ON job_cards(vehicle_id);

CREATE INDEX IF NOT EXISTS idx_job_cards_status
ON job_cards(job_status);

CREATE INDEX IF NOT EXISTS idx_job_cards_date
ON job_cards(check_in_date);

CREATE INDEX IF NOT EXISTS idx_inspections_job
ON inspections(job_id);

CREATE INDEX IF NOT EXISTS idx_estimates_job
ON repair_estimates(job_id);

CREATE INDEX IF NOT EXISTS idx_approvals_estimate
ON approvals(estimate_id);

CREATE INDEX IF NOT EXISTS idx_assignments_mechanic
ON job_assignments(mechanic_id);

CREATE INDEX IF NOT EXISTS idx_parts_name
ON parts(part_name);

CREATE INDEX IF NOT EXISTS idx_parts_used_job
ON parts_used(job_id);

CREATE INDEX IF NOT EXISTS idx_stock_movements_part
ON stock_movements(part_id);

CREATE INDEX IF NOT EXISTS idx_invoices_date
ON invoices(invoice_date);

CREATE INDEX IF NOT EXISTS idx_payments_invoice
ON payments(invoice_id);