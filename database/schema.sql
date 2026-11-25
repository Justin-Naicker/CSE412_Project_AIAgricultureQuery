--
-- PostgreSQL database dump
--

\restrict I8XQkJaJrBwpnvYdSNRiutfAKlt6K74jg8phBkl4YrfhehPfVVuSCw41NAM1JJP

-- Dumped from database version 18.6
-- Dumped by pg_dump version 18.6

SET statement_timeout = 0;
SET lock_timeout = 0;
SET idle_in_transaction_session_timeout = 0;
SET transaction_timeout = 0;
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
-- Name: faostat_s; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.faostat_s (
    area_code text,
    area_code_m49 text,
    area text,
    item_code text,
    item_code_cpc text,
    item text,
    element_code text,
    element text,
    year_code text,
    year text,
    unit text,
    value text,
    flag text,
    note text
);


--
-- Name: agricultural_data; Type: VIEW; Schema: public; Owner: -
--

CREATE VIEW public.agricultural_data AS
 SELECT area AS country,
    item AS product,
    element AS measurement,
    (year)::integer AS year,
        CASE
            WHEN ((element = 'Yield'::text) AND (unit = 'kg/ha'::text)) THEN ((value)::numeric / (1000)::numeric)
            ELSE (value)::numeric
        END AS value,
        CASE
            WHEN ((element = 'Yield'::text) AND (unit = 'kg/ha'::text)) THEN 't/ha'::text
            ELSE unit
        END AS unit
   FROM public.faostat_s
  WHERE ((year ~ '^[0-9]{4}$'::text) AND (value ~ '^-?[0-9]+([.][0-9]+)?$'::text));


--
-- Name: country; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.country (
    country_code character varying(10) NOT NULL,
    country_name character varying(100) NOT NULL,
    hemisphere character varying(20)
);


--
-- Name: country_agricultural; Type: VIEW; Schema: public; Owner: -
--

CREATE VIEW public.country_agricultural AS
 SELECT agricultural_data.country,
    agricultural_data.product,
    agricultural_data.measurement,
    agricultural_data.year,
    agricultural_data.value,
    agricultural_data.unit
   FROM (public.agricultural_data
     JOIN public.country ON ((agricultural_data.country = (country.country_name)::text)));


--
-- Name: country_agricultural_data; Type: VIEW; Schema: public; Owner: -
--

CREATE VIEW public.country_agricultural_data AS
 SELECT agricultural_data.country,
    agricultural_data.product,
    agricultural_data.measurement,
    agricultural_data.year,
    agricultural_data.value,
    agricultural_data.unit
   FROM (public.agricultural_data
     JOIN public.country ON ((agricultural_data.country = (country.country_name)::text)));


--
-- Name: country_region; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.country_region (
    country_code character varying(10) NOT NULL,
    region_code character varying(10) NOT NULL
);


--
-- Name: crop; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.crop (
    item_code character varying(20) NOT NULL,
    crop_group character varying(50)
);


--
-- Name: element; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.element (
    element_code character varying(20) NOT NULL,
    element_name character varying(100) NOT NULL,
    unit character varying(30)
);


--
-- Name: faostat_observations; Type: VIEW; Schema: public; Owner: -
--

CREATE VIEW public.faostat_observations AS
 SELECT area_code AS country_code,
    area AS country_name,
    item_code,
    item AS item_name,
    element_code,
    element AS element_name,
    (year)::integer AS year,
        CASE
            WHEN ((element = 'Yield'::text) AND (unit = 'kg/ha'::text)) THEN ((value)::numeric / (1000)::numeric)
            ELSE (value)::numeric
        END AS value,
        CASE
            WHEN ((element = 'Yield'::text) AND (unit = 'kg/ha'::text)) THEN 't/ha'::text
            ELSE unit
        END AS unit,
    flag
   FROM public.faostat_s
  WHERE ((year ~ '^[0-9]{4}$'::text) AND (value ~ '^-?[0-9]+([.][0-9]+)?$'::text));


--
-- Name: faostat_country_observations; Type: VIEW; Schema: public; Owner: -
--

CREATE VIEW public.faostat_country_observations AS
 SELECT f.country_code,
    f.country_name,
    f.item_code,
    f.item_name,
    f.element_code,
    f.element_name,
    f.year,
    f.value,
    f.unit,
    f.flag
   FROM (public.faostat_observations f
     JOIN public.country c ON ((lower(f.country_name) = lower((c.country_name)::text))));


--
-- Name: item; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.item (
    item_code character varying(20) NOT NULL,
    item_name character varying(100) NOT NULL,
    item_type character varying(20)
);


--
-- Name: livestock; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.livestock (
    item_code character varying(20) NOT NULL,
    livestock_category character varying(50)
);


--
-- Name: observation; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.observation (
    obs_id integer NOT NULL,
    value numeric(18,4),
    year integer,
    element_code character varying(20) NOT NULL,
    item_code character varying(20) NOT NULL,
    country_code character varying(10) NOT NULL
);


--
-- Name: region; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.region (
    region_code character varying(10) NOT NULL,
    region_name character varying(100) NOT NULL
);


--
-- Name: satellite_result; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.satellite_result (
    srid integer NOT NULL,
    retrieved_at timestamp without time zone,
    unit character varying(30),
    satellite_area numeric(18,4),
    year integer,
    item_code character varying(20) NOT NULL,
    country_code character varying(10) NOT NULL
);


--
-- Name: country country_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.country
    ADD CONSTRAINT country_pkey PRIMARY KEY (country_code);


--
-- Name: country_region country_region_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.country_region
    ADD CONSTRAINT country_region_pkey PRIMARY KEY (country_code, region_code);


--
-- Name: crop crop_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.crop
    ADD CONSTRAINT crop_pkey PRIMARY KEY (item_code);


--
-- Name: element element_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.element
    ADD CONSTRAINT element_pkey PRIMARY KEY (element_code);


--
-- Name: item item_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.item
    ADD CONSTRAINT item_pkey PRIMARY KEY (item_code);


--
-- Name: livestock livestock_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.livestock
    ADD CONSTRAINT livestock_pkey PRIMARY KEY (item_code);


--
-- Name: observation observation_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.observation
    ADD CONSTRAINT observation_pkey PRIMARY KEY (obs_id);


--
-- Name: region region_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.region
    ADD CONSTRAINT region_pkey PRIMARY KEY (region_code);


--
-- Name: satellite_result satellite_result_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.satellite_result
    ADD CONSTRAINT satellite_result_pkey PRIMARY KEY (srid);


--
-- Name: country_region country_region_country_code_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.country_region
    ADD CONSTRAINT country_region_country_code_fkey FOREIGN KEY (country_code) REFERENCES public.country(country_code);


--
-- Name: country_region country_region_region_code_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.country_region
    ADD CONSTRAINT country_region_region_code_fkey FOREIGN KEY (region_code) REFERENCES public.region(region_code);


--
-- Name: crop crop_item_code_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.crop
    ADD CONSTRAINT crop_item_code_fkey FOREIGN KEY (item_code) REFERENCES public.item(item_code) ON DELETE CASCADE;


--
-- Name: livestock livestock_item_code_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.livestock
    ADD CONSTRAINT livestock_item_code_fkey FOREIGN KEY (item_code) REFERENCES public.item(item_code) ON DELETE CASCADE;


--
-- Name: observation observation_country_code_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.observation
    ADD CONSTRAINT observation_country_code_fkey FOREIGN KEY (country_code) REFERENCES public.country(country_code);


--
-- Name: observation observation_element_code_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.observation
    ADD CONSTRAINT observation_element_code_fkey FOREIGN KEY (element_code) REFERENCES public.element(element_code);


--
-- Name: observation observation_item_code_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.observation
    ADD CONSTRAINT observation_item_code_fkey FOREIGN KEY (item_code) REFERENCES public.item(item_code);


--
-- Name: satellite_result satellite_result_country_code_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.satellite_result
    ADD CONSTRAINT satellite_result_country_code_fkey FOREIGN KEY (country_code) REFERENCES public.country(country_code);


--
-- Name: satellite_result satellite_result_item_code_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.satellite_result
    ADD CONSTRAINT satellite_result_item_code_fkey FOREIGN KEY (item_code) REFERENCES public.item(item_code);


--
-- PostgreSQL database dump complete
--

\unrestrict I8XQkJaJrBwpnvYdSNRiutfAKlt6K74jg8phBkl4YrfhehPfVVuSCw41NAM1JJP

