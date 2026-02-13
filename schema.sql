--
-- PostgreSQL database dump
--

\restrict QJBOdcgf3tBOhtzDZTcgVRfwujaYVS9eY2rcFqFfBNqVbJjvB0Iuq7kfjDhBraH

-- Dumped from database version 16.11
-- Dumped by pg_dump version 16.11

SET statement_timeout = 0;
SET lock_timeout = 0;
SET idle_in_transaction_session_timeout = 0;
SET client_encoding = 'UTF8';
SET standard_conforming_strings = on;
SELECT pg_catalog.set_config('search_path', '', false);
SET check_function_bodies = false;
SET xmloption = content;
SET client_min_messages = warning;
SET row_security = off;

SET default_tablespace = '';

SET default_table_access_method = heap;

--
-- Name: eia_monthly_prices; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.eia_monthly_prices (
    series text NOT NULL,
    price_month date NOT NULL,
    price numeric NOT NULL,
    units text,
    source text DEFAULT 'EIA'::text,
    loaded_at timestamp with time zone DEFAULT now()
);


ALTER TABLE public.eia_monthly_prices OWNER TO postgres;

--
-- Name: lines_rolled; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.lines_rolled (
    line_id bigint NOT NULL,
    statement_id bigint,
    operator text,
    owner text,
    property_id text,
    property_name text,
    state text,
    county text,
    api text,
    product text,
    prod_month date,
    volume_uom text,
    btu numeric,
    property_volume numeric,
    price numeric,
    property_value numeric,
    property_deductions_total numeric,
    property_taxes_total numeric,
    property_net numeric,
    owner_volume numeric,
    owner_value numeric,
    owner_deductions_total numeric,
    owner_taxes_total numeric,
    owner_net numeric,
    owner_realized_price numeric,
    property_realized_price numeric,
    owner_deduct_per_unit numeric,
    property_deduct_per_unit numeric,
    owner_tax_per_unit numeric,
    property_tax_per_unit numeric,
    owner_netback_per_unit numeric,
    property_netback_per_unit numeric,
    owner_diff_vs_stmt_price numeric,
    property_diff_vs_stmt_price numeric,
    deduction_codes text,
    tax_codes text,
    stmt_price numeric
);


ALTER TABLE public.lines_rolled OWNER TO postgres;

--
-- Name: lines_rolled_line_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.lines_rolled_line_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.lines_rolled_line_id_seq OWNER TO postgres;

--
-- Name: lines_rolled_line_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.lines_rolled_line_id_seq OWNED BY public.lines_rolled.line_id;


--
-- Name: state_monthly_prod; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.state_monthly_prod (
    state_prod_id bigint NOT NULL,
    api10 character(10) NOT NULL,
    prod_month date NOT NULL,
    oil_bbl numeric,
    gas_mcf numeric,
    water_bbl numeric,
    boe numeric,
    days integer,
    well_name text,
    well_number text,
    operator_company_name text,
    reservoir text,
    landing_zone text,
    well_status text,
    production_type text,
    entity_type text,
    source_file text,
    loaded_at timestamp with time zone DEFAULT now()
);


ALTER TABLE public.state_monthly_prod OWNER TO postgres;

--
-- Name: state_monthly_prod_state_prod_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.state_monthly_prod_state_prod_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.state_monthly_prod_state_prod_id_seq OWNER TO postgres;

--
-- Name: state_monthly_prod_state_prod_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.state_monthly_prod_state_prod_id_seq OWNED BY public.state_monthly_prod.state_prod_id;


--
-- Name: statements; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.statements (
    statement_id bigint NOT NULL,
    file_hash text,
    filename text,
    operator text,
    owner text,
    check_number text,
    check_date date,
    check_amount numeric,
    imported_at timestamp without time zone DEFAULT now()
);


ALTER TABLE public.statements OWNER TO postgres;

--
-- Name: statements_statement_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.statements_statement_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.statements_statement_id_seq OWNER TO postgres;

--
-- Name: statements_statement_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.statements_statement_id_seq OWNED BY public.statements.statement_id;


--
-- Name: stg_eia_hh; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.stg_eia_hh (
    "Date" text,
    "Henry Hub Natural Gas Spot Price (Dollars per Million Btu)" text
);


ALTER TABLE public.stg_eia_hh OWNER TO postgres;

--
-- Name: stg_eia_wti; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.stg_eia_wti (
    "Date" text,
    "Cushing, OK WTI Spot Price FOB (Dollars per Barrel)" text
);


ALTER TABLE public.stg_eia_wti OWNER TO postgres;

--
-- Name: stg_state_prod; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.stg_state_prod (
    "API/UWI" text,
    api_10 text,
    "Monthly Production Date" text,
    "Monthly Oil" text,
    "Monthly Gas" text,
    "Monthly Water" text,
    "Monthly BOE" text,
    "Days" text,
    "Cum Oil" text,
    "Cum Gas" text,
    "Cum Water" text,
    "Avg Oil" text,
    "Avg Gas" text,
    "Avg Water" text,
    "Daily Avg BOE" text,
    "Reservoir" text,
    "DI Landing Zone" text,
    "Well Name" text,
    "Well Number" text,
    "Operator Company Name" text,
    "Production Type" text,
    "Well Status" text,
    "Entity Type" text,
    "Total Proppant" text,
    "Total Fluid" text,
    "Gross Perforated Interval" text,
    "DI Lateral Length" text,
    "Producing Month Number" text,
    "Monthly Oil Per perforated Ft" text,
    "Monthly Gas Per perforated Ft" text,
    "Monthly BOE Per perforated Ft" text,
    "Daily Avg Oil Per perforated Ft" text,
    "Daily Avg Gas Per perforated Ft" text,
    "Daily Avg BOE Per perforated Ft" text,
    "Cum Oil Per perforated Ft" text,
    "Cum Gas Per perforated Ft" text,
    "Cum BOE Per perforated Ft" text
);


ALTER TABLE public.stg_state_prod OWNER TO postgres;

--
-- Name: v_operator_monthly; Type: VIEW; Schema: public; Owner: postgres
--

CREATE VIEW public.v_operator_monthly AS
 SELECT operator,
    property_id,
    property_name,
    product,
    prod_month,
    property_volume AS volume,
    property_value AS gross_revenue,
    property_deductions_total AS deductions,
    property_taxes_total AS taxes,
    property_net AS net_revenue,
    property_netback_per_unit AS netback_per_unit,
    deduction_codes,
    tax_codes
   FROM public.lines_rolled;


ALTER VIEW public.v_operator_monthly OWNER TO postgres;

--
-- Name: v_owner_monthly; Type: VIEW; Schema: public; Owner: postgres
--

CREATE VIEW public.v_owner_monthly AS
 SELECT statement_id,
    operator,
    owner,
    property_id,
    property_name,
    product,
    prod_month,
    stmt_price,
    owner_volume AS volume,
    owner_value AS gross_revenue,
    owner_deductions_total AS gross_deductions,
    owner_taxes_total AS gross_taxes,
    ((owner_value - owner_deductions_total) - owner_taxes_total) AS net_revenue,
    (((owner_value - owner_deductions_total) - owner_taxes_total) / NULLIF(owner_volume, (0)::numeric)) AS netback_per_unit,
    owner_realized_price,
    owner_diff_vs_stmt_price,
    deduction_codes,
    tax_codes
   FROM public.lines_rolled;


ALTER VIEW public.v_owner_monthly OWNER TO postgres;

--
-- Name: v_property_monthly; Type: VIEW; Schema: public; Owner: postgres
--

CREATE VIEW public.v_property_monthly AS
 SELECT operator,
    property_id,
    property_name,
    product,
    prod_month,
    sum(property_volume) AS volume,
    sum(property_value) AS gross_revenue,
    sum(property_deductions_total) AS deductions,
    sum(property_taxes_total) AS taxes,
    sum(property_net) AS net_revenue,
    (sum(property_net) / NULLIF(sum(property_volume), (0)::numeric)) AS netback_per_unit
   FROM public.lines_rolled
  GROUP BY operator, property_id, property_name, product, prod_month
  ORDER BY prod_month, operator, property_name, product;


ALTER VIEW public.v_property_monthly OWNER TO postgres;

--
-- Name: v_property_monthly_detail; Type: VIEW; Schema: public; Owner: postgres
--

CREATE VIEW public.v_property_monthly_detail AS
 SELECT statement_id,
    operator,
    owner,
    property_id,
    property_name,
    product,
    prod_month,
    stmt_price,
    property_volume AS volume,
    property_value AS gross_revenue,
    property_deductions_total AS gross_deductions,
    property_taxes_total AS gross_taxes,
    ((property_value - property_deductions_total) - property_taxes_total) AS net_revenue,
    (((property_value - property_deductions_total) - property_taxes_total) / NULLIF(property_volume, (0)::numeric)) AS netback_per_unit,
    property_realized_price,
    property_diff_vs_stmt_price,
    deduction_codes,
    tax_codes
   FROM public.lines_rolled;


ALTER VIEW public.v_property_monthly_detail OWNER TO postgres;

--
-- Name: v_property_monthly_nodup; Type: VIEW; Schema: public; Owner: postgres
--

CREATE VIEW public.v_property_monthly_nodup AS
 SELECT operator,
    property_id,
    property_name,
    api,
    product,
    prod_month,
    stmt_price,
    property_volume AS volume,
    property_value AS gross_revenue,
    property_deductions_total AS gross_deductions,
    property_taxes_total AS gross_taxes,
    ((property_value - property_deductions_total) - property_taxes_total) AS net_revenue,
    (((property_value - property_deductions_total) - property_taxes_total) / NULLIF(property_volume, (0)::numeric)) AS netback_per_unit,
    property_realized_price,
    property_diff_vs_stmt_price,
    deduction_codes,
    tax_codes
   FROM ( SELECT lines_rolled.line_id,
            lines_rolled.statement_id,
            lines_rolled.operator,
            lines_rolled.owner,
            lines_rolled.property_id,
            lines_rolled.property_name,
            lines_rolled.state,
            lines_rolled.county,
            lines_rolled.api,
            lines_rolled.product,
            lines_rolled.prod_month,
            lines_rolled.volume_uom,
            lines_rolled.btu,
            lines_rolled.property_volume,
            lines_rolled.price,
            lines_rolled.property_value,
            lines_rolled.property_deductions_total,
            lines_rolled.property_taxes_total,
            lines_rolled.property_net,
            lines_rolled.owner_volume,
            lines_rolled.owner_value,
            lines_rolled.owner_deductions_total,
            lines_rolled.owner_taxes_total,
            lines_rolled.owner_net,
            lines_rolled.owner_realized_price,
            lines_rolled.property_realized_price,
            lines_rolled.owner_deduct_per_unit,
            lines_rolled.property_deduct_per_unit,
            lines_rolled.owner_tax_per_unit,
            lines_rolled.property_tax_per_unit,
            lines_rolled.owner_netback_per_unit,
            lines_rolled.property_netback_per_unit,
            lines_rolled.owner_diff_vs_stmt_price,
            lines_rolled.property_diff_vs_stmt_price,
            lines_rolled.deduction_codes,
            lines_rolled.tax_codes,
            lines_rolled.stmt_price,
            row_number() OVER (PARTITION BY lines_rolled.operator, lines_rolled.property_id, lines_rolled.product, lines_rolled.prod_month ORDER BY lines_rolled.property_net DESC NULLS LAST, lines_rolled.property_volume DESC NULLS LAST, lines_rolled.statement_id DESC) AS rn
           FROM public.lines_rolled) x
  WHERE (rn = 1);


ALTER VIEW public.v_property_monthly_nodup OWNER TO postgres;

--
-- Name: v_property_monthly_nodup_api10; Type: VIEW; Schema: public; Owner: postgres
--

CREATE VIEW public.v_property_monthly_nodup_api10 AS
 SELECT operator,
    property_id,
    property_name,
    (lpad(regexp_replace(api, '\D'::text, ''::text, 'g'::text), 10, '0'::text))::character(10) AS api10,
    product,
    prod_month,
    stmt_price,
    volume,
    gross_revenue,
    gross_deductions,
    gross_taxes,
    net_revenue,
    netback_per_unit,
    property_realized_price,
    property_diff_vs_stmt_price,
    deduction_codes,
    tax_codes
   FROM public.v_property_monthly_nodup
  WHERE ((api IS NOT NULL) AND (api <> ''::text));


ALTER VIEW public.v_property_monthly_nodup_api10 OWNER TO postgres;

--
-- Name: v_unified_property_month; Type: VIEW; Schema: public; Owner: postgres
--

CREATE VIEW public.v_unified_property_month AS
 WITH state_api AS (
         SELECT DISTINCT state_monthly_prod.api10
           FROM public.state_monthly_prod
        )
 SELECT e.operator,
    e.property_id,
    e.property_name,
    e.api10,
    e.product,
    e.prod_month,
    e.volume AS stmt_volume,
    e.gross_revenue,
    e.gross_deductions,
    e.gross_taxes,
    e.net_revenue,
    e.netback_per_unit,
    e.stmt_price,
    e.property_realized_price,
    e.property_diff_vs_stmt_price,
    e.deduction_codes,
    e.tax_codes,
    sp.oil_bbl AS state_oil_bbl,
    sp.gas_mcf AS state_gas_mcf,
    sp.water_bbl AS state_water_bbl,
    sp.boe AS state_boe,
    sp.days AS state_days,
        CASE
            WHEN (sp.api10 IS NOT NULL) THEN 'matched'::text
            WHEN (sa.api10 IS NOT NULL) THEN 'api_in_state_other_month'::text
            ELSE 'api_not_in_state'::text
        END AS state_match_status,
        CASE
            WHEN (e.product = ANY (ARRAY['OIL'::text, 'NGL'::text])) THEN 'WTI'::text
            WHEN (e.product = 'GAS'::text) THEN 'HENRY_HUB'::text
            ELSE NULL::text
        END AS benchmark_series,
        CASE
            WHEN (e.product = ANY (ARRAY['OIL'::text, 'NGL'::text])) THEN wti.price
            WHEN (e.product = 'GAS'::text) THEN hh.price
            ELSE NULL::numeric
        END AS benchmark_price,
        CASE
            WHEN (e.product = ANY (ARRAY['OIL'::text, 'NGL'::text])) THEN 'USD/bbl'::text
            WHEN (e.product = 'GAS'::text) THEN 'USD/MMBtu'::text
            ELSE NULL::text
        END AS benchmark_price_unit,
        CASE
            WHEN (e.product = 'NGL'::text) THEN (e.volume / 42.0)
            WHEN (e.product = 'OIL'::text) THEN e.volume
            ELSE NULL::numeric
        END AS stmt_volume_bbl_equiv,
        CASE
            WHEN (e.product = 'NGL'::text) THEN (e.property_realized_price * 42.0)
            WHEN (e.product = 'OIL'::text) THEN e.property_realized_price
            ELSE NULL::numeric
        END AS stmt_realized_price_bbl_equiv,
        CASE
            WHEN (e.product = 'NGL'::text) THEN (wti.price / 42.0)
            ELSE NULL::numeric
        END AS wti_price_gal_equiv,
        CASE
            WHEN (e.product = 'OIL'::text) THEN (e.property_realized_price - wti.price)
            WHEN (e.product = 'NGL'::text) THEN ((e.property_realized_price * 42.0) - wti.price)
            WHEN (e.product = 'GAS'::text) THEN (e.property_realized_price - hh.price)
            ELSE NULL::numeric
        END AS realized_minus_benchmark
   FROM ((((public.v_property_monthly_nodup_api10 e
     LEFT JOIN public.state_monthly_prod sp ON (((sp.api10 = e.api10) AND (sp.prod_month = e.prod_month))))
     LEFT JOIN state_api sa ON ((sa.api10 = e.api10)))
     LEFT JOIN public.eia_monthly_prices wti ON (((wti.series = 'WTI'::text) AND (wti.price_month = e.prod_month))))
     LEFT JOIN public.eia_monthly_prices hh ON (((hh.series = 'HENRY_HUB'::text) AND (hh.price_month = e.prod_month))));


ALTER VIEW public.v_unified_property_month OWNER TO postgres;

--
-- Name: lines_rolled line_id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.lines_rolled ALTER COLUMN line_id SET DEFAULT nextval('public.lines_rolled_line_id_seq'::regclass);


--
-- Name: state_monthly_prod state_prod_id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.state_monthly_prod ALTER COLUMN state_prod_id SET DEFAULT nextval('public.state_monthly_prod_state_prod_id_seq'::regclass);


--
-- Name: statements statement_id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.statements ALTER COLUMN statement_id SET DEFAULT nextval('public.statements_statement_id_seq'::regclass);


--
-- Name: eia_monthly_prices eia_monthly_prices_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.eia_monthly_prices
    ADD CONSTRAINT eia_monthly_prices_pkey PRIMARY KEY (series, price_month);


--
-- Name: lines_rolled lines_rolled_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.lines_rolled
    ADD CONSTRAINT lines_rolled_pkey PRIMARY KEY (line_id);


--
-- Name: state_monthly_prod state_monthly_prod_api10_prod_month_key; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.state_monthly_prod
    ADD CONSTRAINT state_monthly_prod_api10_prod_month_key UNIQUE (api10, prod_month);


--
-- Name: state_monthly_prod state_monthly_prod_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.state_monthly_prod
    ADD CONSTRAINT state_monthly_prod_pkey PRIMARY KEY (state_prod_id);


--
-- Name: statements statements_file_hash_key; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.statements
    ADD CONSTRAINT statements_file_hash_key UNIQUE (file_hash);


--
-- Name: statements statements_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.statements
    ADD CONSTRAINT statements_pkey PRIMARY KEY (statement_id);


--
-- Name: idx_lines_rolled_operator_month; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX idx_lines_rolled_operator_month ON public.lines_rolled USING btree (operator, prod_month, product);


--
-- Name: idx_state_monthly_prod_api_month; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX idx_state_monthly_prod_api_month ON public.state_monthly_prod USING btree (api10, prod_month);


--
-- Name: lines_rolled lines_rolled_statement_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.lines_rolled
    ADD CONSTRAINT lines_rolled_statement_id_fkey FOREIGN KEY (statement_id) REFERENCES public.statements(statement_id);


--
-- PostgreSQL database dump complete
--

\unrestrict QJBOdcgf3tBOhtzDZTcgVRfwujaYVS9eY2rcFqFfBNqVbJjvB0Iuq7kfjDhBraH

