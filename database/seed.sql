--
-- PostgreSQL database dump
--

\restrict rvDxRG8IaRbEJE3ayunhA5SHsC7tKqBi7Ei5k5KUf8DNc4H3AFIuTchFh5LihqL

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

--
-- Data for Name: country; Type: TABLE DATA; Schema: public; Owner: -
--

INSERT INTO public.country (country_code, country_name, hemisphere) VALUES ('CAN', 'Canada', 'Northern');
INSERT INTO public.country (country_code, country_name, hemisphere) VALUES ('IND', 'India', 'Northern');
INSERT INTO public.country (country_code, country_name, hemisphere) VALUES ('CHN', 'China', 'Northern');
INSERT INTO public.country (country_code, country_name, hemisphere) VALUES ('KEN', 'Kenya', 'Both');
INSERT INTO public.country (country_code, country_name, hemisphere) VALUES ('BRA', 'Brazil', 'Both');
INSERT INTO public.country (country_code, country_name, hemisphere) VALUES ('ARG', 'Argentina', 'Southern');


--
-- Data for Name: region; Type: TABLE DATA; Schema: public; Owner: -
--

INSERT INTO public.region (region_code, region_name) VALUES ('AMER', 'Americas');
INSERT INTO public.region (region_code, region_name) VALUES ('ASIA', 'Asia');
INSERT INTO public.region (region_code, region_name) VALUES ('AFR', 'Africa');
INSERT INTO public.region (region_code, region_name) VALUES ('SAMER', 'South America');


--
-- Data for Name: country_region; Type: TABLE DATA; Schema: public; Owner: -
--

INSERT INTO public.country_region (country_code, region_code) VALUES ('CAN', 'AMER');
INSERT INTO public.country_region (country_code, region_code) VALUES ('IND', 'ASIA');
INSERT INTO public.country_region (country_code, region_code) VALUES ('CHN', 'ASIA');
INSERT INTO public.country_region (country_code, region_code) VALUES ('KEN', 'AFR');
INSERT INTO public.country_region (country_code, region_code) VALUES ('BRA', 'AMER');
INSERT INTO public.country_region (country_code, region_code) VALUES ('BRA', 'SAMER');
INSERT INTO public.country_region (country_code, region_code) VALUES ('ARG', 'AMER');
INSERT INTO public.country_region (country_code, region_code) VALUES ('ARG', 'SAMER');


--
-- Data for Name: item; Type: TABLE DATA; Schema: public; Owner: -
--

INSERT INTO public.item (item_code, item_name, item_type) VALUES ('MAIZE', 'Maize', 'Crop');
INSERT INTO public.item (item_code, item_name, item_type) VALUES ('WHEAT', 'Wheat', 'Crop');
INSERT INTO public.item (item_code, item_name, item_type) VALUES ('COFFEE', 'Coffee', 'Crop');
INSERT INTO public.item (item_code, item_name, item_type) VALUES ('SUGARCANE', 'Sugarcane', 'Crop');
INSERT INTO public.item (item_code, item_name, item_type) VALUES ('CATTLE', 'Cattle', 'Livestock');
INSERT INTO public.item (item_code, item_name, item_type) VALUES ('CHICKENS', 'Chickens', 'Livestock');


--
-- Data for Name: crop; Type: TABLE DATA; Schema: public; Owner: -
--

INSERT INTO public.crop (item_code, crop_group) VALUES ('MAIZE', 'Cereals');
INSERT INTO public.crop (item_code, crop_group) VALUES ('WHEAT', 'Cereals');
INSERT INTO public.crop (item_code, crop_group) VALUES ('COFFEE', 'Beverage crops');
INSERT INTO public.crop (item_code, crop_group) VALUES ('SUGARCANE', 'Sugar crops');


--
-- Data for Name: element; Type: TABLE DATA; Schema: public; Owner: -
--

INSERT INTO public.element (element_code, element_name, unit) VALUES ('E_PROD', 'Production', 't');
INSERT INTO public.element (element_code, element_name, unit) VALUES ('E_AREA', 'Area harvested', 'ha');
INSERT INTO public.element (element_code, element_name, unit) VALUES ('E_YIELD', 'Yield', 't/ha');
INSERT INTO public.element (element_code, element_name, unit) VALUES ('E_STOCK', 'Stocks', 'head');


--
-- Data for Name: livestock; Type: TABLE DATA; Schema: public; Owner: -
--

INSERT INTO public.livestock (item_code, livestock_category) VALUES ('CATTLE', 'Bovines');
INSERT INTO public.livestock (item_code, livestock_category) VALUES ('CHICKENS', 'Poultry');


--
-- Data for Name: observation; Type: TABLE DATA; Schema: public; Owner: -
--

INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (1, 61000.0000, 2020, 'E_STOCK', 'CATTLE', 'ARG');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (2, 61250.0000, 2021, 'E_STOCK', 'CATTLE', 'ARG');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (3, 61500.0000, 2022, 'E_STOCK', 'CATTLE', 'ARG');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (4, 62000.0000, 2020, 'E_STOCK', 'CHICKENS', 'ARG');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (5, 62250.0000, 2021, 'E_STOCK', 'CHICKENS', 'ARG');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (6, 62500.0000, 2022, 'E_STOCK', 'CHICKENS', 'ARG');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (7, 6300.0000, 2020, 'E_AREA', 'COFFEE', 'ARG');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (8, 42525.0000, 2020, 'E_PROD', 'COFFEE', 'ARG');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (9, 6.7500, 2020, 'E_YIELD', 'COFFEE', 'ARG');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (10, 6310.0000, 2021, 'E_AREA', 'COFFEE', 'ARG');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (11, 43223.5000, 2021, 'E_PROD', 'COFFEE', 'ARG');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (12, 6.8500, 2021, 'E_YIELD', 'COFFEE', 'ARG');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (13, 6320.0000, 2022, 'E_AREA', 'COFFEE', 'ARG');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (14, 43924.0000, 2022, 'E_PROD', 'COFFEE', 'ARG');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (15, 6.9500, 2022, 'E_YIELD', 'COFFEE', 'ARG');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (16, 6100.0000, 2020, 'E_AREA', 'MAIZE', 'ARG');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (17, 38125.0000, 2020, 'E_PROD', 'MAIZE', 'ARG');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (18, 6.2500, 2020, 'E_YIELD', 'MAIZE', 'ARG');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (19, 6110.0000, 2021, 'E_AREA', 'MAIZE', 'ARG');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (20, 38798.5000, 2021, 'E_PROD', 'MAIZE', 'ARG');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (21, 6.3500, 2021, 'E_YIELD', 'MAIZE', 'ARG');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (22, 6120.0000, 2022, 'E_AREA', 'MAIZE', 'ARG');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (23, 39474.0000, 2022, 'E_PROD', 'MAIZE', 'ARG');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (24, 6.4500, 2022, 'E_YIELD', 'MAIZE', 'ARG');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (25, 6400.0000, 2020, 'E_AREA', 'SUGARCANE', 'ARG');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (26, 44800.0000, 2020, 'E_PROD', 'SUGARCANE', 'ARG');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (27, 7.0000, 2020, 'E_YIELD', 'SUGARCANE', 'ARG');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (28, 6410.0000, 2021, 'E_AREA', 'SUGARCANE', 'ARG');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (29, 45511.0000, 2021, 'E_PROD', 'SUGARCANE', 'ARG');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (30, 7.1000, 2021, 'E_YIELD', 'SUGARCANE', 'ARG');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (31, 6420.0000, 2022, 'E_AREA', 'SUGARCANE', 'ARG');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (32, 46224.0000, 2022, 'E_PROD', 'SUGARCANE', 'ARG');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (33, 7.2000, 2022, 'E_YIELD', 'SUGARCANE', 'ARG');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (34, 6200.0000, 2020, 'E_AREA', 'WHEAT', 'ARG');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (35, 40300.0000, 2020, 'E_PROD', 'WHEAT', 'ARG');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (36, 6.5000, 2020, 'E_YIELD', 'WHEAT', 'ARG');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (37, 6210.0000, 2021, 'E_AREA', 'WHEAT', 'ARG');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (38, 40986.0000, 2021, 'E_PROD', 'WHEAT', 'ARG');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (39, 6.6000, 2021, 'E_YIELD', 'WHEAT', 'ARG');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (40, 6220.0000, 2022, 'E_AREA', 'WHEAT', 'ARG');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (41, 41674.0000, 2022, 'E_PROD', 'WHEAT', 'ARG');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (42, 6.7000, 2022, 'E_YIELD', 'WHEAT', 'ARG');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (43, 51000.0000, 2020, 'E_STOCK', 'CATTLE', 'BRA');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (44, 51250.0000, 2021, 'E_STOCK', 'CATTLE', 'BRA');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (45, 51500.0000, 2022, 'E_STOCK', 'CATTLE', 'BRA');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (46, 52000.0000, 2020, 'E_STOCK', 'CHICKENS', 'BRA');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (47, 52250.0000, 2021, 'E_STOCK', 'CHICKENS', 'BRA');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (48, 52500.0000, 2022, 'E_STOCK', 'CHICKENS', 'BRA');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (49, 5300.0000, 2020, 'E_AREA', 'COFFEE', 'BRA');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (50, 30475.0000, 2020, 'E_PROD', 'COFFEE', 'BRA');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (51, 5.7500, 2020, 'E_YIELD', 'COFFEE', 'BRA');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (52, 5310.0000, 2021, 'E_AREA', 'COFFEE', 'BRA');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (53, 31063.5000, 2021, 'E_PROD', 'COFFEE', 'BRA');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (54, 5.8500, 2021, 'E_YIELD', 'COFFEE', 'BRA');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (55, 5320.0000, 2022, 'E_AREA', 'COFFEE', 'BRA');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (56, 31654.0000, 2022, 'E_PROD', 'COFFEE', 'BRA');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (57, 5.9500, 2022, 'E_YIELD', 'COFFEE', 'BRA');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (58, 5100.0000, 2020, 'E_AREA', 'MAIZE', 'BRA');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (59, 26775.0000, 2020, 'E_PROD', 'MAIZE', 'BRA');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (60, 5.2500, 2020, 'E_YIELD', 'MAIZE', 'BRA');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (61, 5110.0000, 2021, 'E_AREA', 'MAIZE', 'BRA');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (62, 27338.5000, 2021, 'E_PROD', 'MAIZE', 'BRA');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (63, 5.3500, 2021, 'E_YIELD', 'MAIZE', 'BRA');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (64, 5120.0000, 2022, 'E_AREA', 'MAIZE', 'BRA');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (65, 27904.0000, 2022, 'E_PROD', 'MAIZE', 'BRA');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (66, 5.4500, 2022, 'E_YIELD', 'MAIZE', 'BRA');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (67, 5400.0000, 2020, 'E_AREA', 'SUGARCANE', 'BRA');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (68, 32400.0000, 2020, 'E_PROD', 'SUGARCANE', 'BRA');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (69, 6.0000, 2020, 'E_YIELD', 'SUGARCANE', 'BRA');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (70, 5410.0000, 2021, 'E_AREA', 'SUGARCANE', 'BRA');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (71, 33001.0000, 2021, 'E_PROD', 'SUGARCANE', 'BRA');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (72, 6.1000, 2021, 'E_YIELD', 'SUGARCANE', 'BRA');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (73, 5420.0000, 2022, 'E_AREA', 'SUGARCANE', 'BRA');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (74, 33604.0000, 2022, 'E_PROD', 'SUGARCANE', 'BRA');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (75, 6.2000, 2022, 'E_YIELD', 'SUGARCANE', 'BRA');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (76, 5200.0000, 2020, 'E_AREA', 'WHEAT', 'BRA');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (77, 28600.0000, 2020, 'E_PROD', 'WHEAT', 'BRA');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (78, 5.5000, 2020, 'E_YIELD', 'WHEAT', 'BRA');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (79, 5210.0000, 2021, 'E_AREA', 'WHEAT', 'BRA');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (80, 29176.0000, 2021, 'E_PROD', 'WHEAT', 'BRA');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (81, 5.6000, 2021, 'E_YIELD', 'WHEAT', 'BRA');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (82, 5220.0000, 2022, 'E_AREA', 'WHEAT', 'BRA');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (83, 29754.0000, 2022, 'E_PROD', 'WHEAT', 'BRA');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (84, 5.7000, 2022, 'E_YIELD', 'WHEAT', 'BRA');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (85, 11000.0000, 2020, 'E_STOCK', 'CATTLE', 'CAN');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (86, 11250.0000, 2021, 'E_STOCK', 'CATTLE', 'CAN');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (87, 11500.0000, 2022, 'E_STOCK', 'CATTLE', 'CAN');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (88, 12000.0000, 2020, 'E_STOCK', 'CHICKENS', 'CAN');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (89, 12250.0000, 2021, 'E_STOCK', 'CHICKENS', 'CAN');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (90, 12500.0000, 2022, 'E_STOCK', 'CHICKENS', 'CAN');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (91, 1300.0000, 2020, 'E_AREA', 'COFFEE', 'CAN');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (92, 2275.0000, 2020, 'E_PROD', 'COFFEE', 'CAN');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (93, 1.7500, 2020, 'E_YIELD', 'COFFEE', 'CAN');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (94, 1310.0000, 2021, 'E_AREA', 'COFFEE', 'CAN');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (95, 2423.5000, 2021, 'E_PROD', 'COFFEE', 'CAN');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (96, 1.8500, 2021, 'E_YIELD', 'COFFEE', 'CAN');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (97, 1320.0000, 2022, 'E_AREA', 'COFFEE', 'CAN');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (98, 2574.0000, 2022, 'E_PROD', 'COFFEE', 'CAN');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (99, 1.9500, 2022, 'E_YIELD', 'COFFEE', 'CAN');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (100, 1100.0000, 2020, 'E_AREA', 'MAIZE', 'CAN');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (101, 1375.0000, 2020, 'E_PROD', 'MAIZE', 'CAN');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (102, 1.2500, 2020, 'E_YIELD', 'MAIZE', 'CAN');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (103, 1110.0000, 2021, 'E_AREA', 'MAIZE', 'CAN');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (104, 1498.5000, 2021, 'E_PROD', 'MAIZE', 'CAN');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (105, 1.3500, 2021, 'E_YIELD', 'MAIZE', 'CAN');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (106, 1120.0000, 2022, 'E_AREA', 'MAIZE', 'CAN');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (107, 1624.0000, 2022, 'E_PROD', 'MAIZE', 'CAN');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (108, 1.4500, 2022, 'E_YIELD', 'MAIZE', 'CAN');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (109, 1400.0000, 2020, 'E_AREA', 'SUGARCANE', 'CAN');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (110, 2800.0000, 2020, 'E_PROD', 'SUGARCANE', 'CAN');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (111, 2.0000, 2020, 'E_YIELD', 'SUGARCANE', 'CAN');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (112, 1410.0000, 2021, 'E_AREA', 'SUGARCANE', 'CAN');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (113, 2961.0000, 2021, 'E_PROD', 'SUGARCANE', 'CAN');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (114, 2.1000, 2021, 'E_YIELD', 'SUGARCANE', 'CAN');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (115, 1420.0000, 2022, 'E_AREA', 'SUGARCANE', 'CAN');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (116, 3124.0000, 2022, 'E_PROD', 'SUGARCANE', 'CAN');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (117, 2.2000, 2022, 'E_YIELD', 'SUGARCANE', 'CAN');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (118, 1200.0000, 2020, 'E_AREA', 'WHEAT', 'CAN');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (119, 1800.0000, 2020, 'E_PROD', 'WHEAT', 'CAN');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (120, 1.5000, 2020, 'E_YIELD', 'WHEAT', 'CAN');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (121, 1210.0000, 2021, 'E_AREA', 'WHEAT', 'CAN');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (122, 1936.0000, 2021, 'E_PROD', 'WHEAT', 'CAN');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (123, 1.6000, 2021, 'E_YIELD', 'WHEAT', 'CAN');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (124, 1220.0000, 2022, 'E_AREA', 'WHEAT', 'CAN');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (125, 2074.0000, 2022, 'E_PROD', 'WHEAT', 'CAN');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (126, 1.7000, 2022, 'E_YIELD', 'WHEAT', 'CAN');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (127, 31000.0000, 2020, 'E_STOCK', 'CATTLE', 'CHN');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (128, 31250.0000, 2021, 'E_STOCK', 'CATTLE', 'CHN');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (129, 31500.0000, 2022, 'E_STOCK', 'CATTLE', 'CHN');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (130, 32000.0000, 2020, 'E_STOCK', 'CHICKENS', 'CHN');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (131, 32250.0000, 2021, 'E_STOCK', 'CHICKENS', 'CHN');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (132, 32500.0000, 2022, 'E_STOCK', 'CHICKENS', 'CHN');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (133, 3300.0000, 2020, 'E_AREA', 'COFFEE', 'CHN');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (134, 12375.0000, 2020, 'E_PROD', 'COFFEE', 'CHN');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (135, 3.7500, 2020, 'E_YIELD', 'COFFEE', 'CHN');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (136, 3310.0000, 2021, 'E_AREA', 'COFFEE', 'CHN');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (137, 12743.5000, 2021, 'E_PROD', 'COFFEE', 'CHN');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (138, 3.8500, 2021, 'E_YIELD', 'COFFEE', 'CHN');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (139, 3320.0000, 2022, 'E_AREA', 'COFFEE', 'CHN');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (140, 13114.0000, 2022, 'E_PROD', 'COFFEE', 'CHN');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (141, 3.9500, 2022, 'E_YIELD', 'COFFEE', 'CHN');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (142, 3100.0000, 2020, 'E_AREA', 'MAIZE', 'CHN');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (143, 10075.0000, 2020, 'E_PROD', 'MAIZE', 'CHN');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (144, 3.2500, 2020, 'E_YIELD', 'MAIZE', 'CHN');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (145, 3110.0000, 2021, 'E_AREA', 'MAIZE', 'CHN');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (146, 10418.5000, 2021, 'E_PROD', 'MAIZE', 'CHN');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (147, 3.3500, 2021, 'E_YIELD', 'MAIZE', 'CHN');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (148, 3120.0000, 2022, 'E_AREA', 'MAIZE', 'CHN');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (149, 10764.0000, 2022, 'E_PROD', 'MAIZE', 'CHN');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (150, 3.4500, 2022, 'E_YIELD', 'MAIZE', 'CHN');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (151, 3400.0000, 2020, 'E_AREA', 'SUGARCANE', 'CHN');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (152, 13600.0000, 2020, 'E_PROD', 'SUGARCANE', 'CHN');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (153, 4.0000, 2020, 'E_YIELD', 'SUGARCANE', 'CHN');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (154, 3410.0000, 2021, 'E_AREA', 'SUGARCANE', 'CHN');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (155, 13981.0000, 2021, 'E_PROD', 'SUGARCANE', 'CHN');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (156, 4.1000, 2021, 'E_YIELD', 'SUGARCANE', 'CHN');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (157, 3420.0000, 2022, 'E_AREA', 'SUGARCANE', 'CHN');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (158, 14364.0000, 2022, 'E_PROD', 'SUGARCANE', 'CHN');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (159, 4.2000, 2022, 'E_YIELD', 'SUGARCANE', 'CHN');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (160, 3200.0000, 2020, 'E_AREA', 'WHEAT', 'CHN');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (161, 11200.0000, 2020, 'E_PROD', 'WHEAT', 'CHN');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (162, 3.5000, 2020, 'E_YIELD', 'WHEAT', 'CHN');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (163, 3210.0000, 2021, 'E_AREA', 'WHEAT', 'CHN');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (164, 11556.0000, 2021, 'E_PROD', 'WHEAT', 'CHN');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (165, 3.6000, 2021, 'E_YIELD', 'WHEAT', 'CHN');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (166, 3220.0000, 2022, 'E_AREA', 'WHEAT', 'CHN');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (167, 11914.0000, 2022, 'E_PROD', 'WHEAT', 'CHN');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (168, 3.7000, 2022, 'E_YIELD', 'WHEAT', 'CHN');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (169, 21000.0000, 2020, 'E_STOCK', 'CATTLE', 'IND');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (170, 21250.0000, 2021, 'E_STOCK', 'CATTLE', 'IND');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (171, 21500.0000, 2022, 'E_STOCK', 'CATTLE', 'IND');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (172, 22000.0000, 2020, 'E_STOCK', 'CHICKENS', 'IND');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (173, 22250.0000, 2021, 'E_STOCK', 'CHICKENS', 'IND');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (174, 22500.0000, 2022, 'E_STOCK', 'CHICKENS', 'IND');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (175, 2300.0000, 2020, 'E_AREA', 'COFFEE', 'IND');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (176, 6325.0000, 2020, 'E_PROD', 'COFFEE', 'IND');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (177, 2.7500, 2020, 'E_YIELD', 'COFFEE', 'IND');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (178, 2310.0000, 2021, 'E_AREA', 'COFFEE', 'IND');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (179, 6583.5000, 2021, 'E_PROD', 'COFFEE', 'IND');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (180, 2.8500, 2021, 'E_YIELD', 'COFFEE', 'IND');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (181, 2320.0000, 2022, 'E_AREA', 'COFFEE', 'IND');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (182, 6844.0000, 2022, 'E_PROD', 'COFFEE', 'IND');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (183, 2.9500, 2022, 'E_YIELD', 'COFFEE', 'IND');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (184, 2100.0000, 2020, 'E_AREA', 'MAIZE', 'IND');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (185, 4725.0000, 2020, 'E_PROD', 'MAIZE', 'IND');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (186, 2.2500, 2020, 'E_YIELD', 'MAIZE', 'IND');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (187, 2110.0000, 2021, 'E_AREA', 'MAIZE', 'IND');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (188, 4958.5000, 2021, 'E_PROD', 'MAIZE', 'IND');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (189, 2.3500, 2021, 'E_YIELD', 'MAIZE', 'IND');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (190, 2120.0000, 2022, 'E_AREA', 'MAIZE', 'IND');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (191, 5194.0000, 2022, 'E_PROD', 'MAIZE', 'IND');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (192, 2.4500, 2022, 'E_YIELD', 'MAIZE', 'IND');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (193, 2400.0000, 2020, 'E_AREA', 'SUGARCANE', 'IND');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (194, 7200.0000, 2020, 'E_PROD', 'SUGARCANE', 'IND');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (195, 3.0000, 2020, 'E_YIELD', 'SUGARCANE', 'IND');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (196, 2410.0000, 2021, 'E_AREA', 'SUGARCANE', 'IND');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (197, 7471.0000, 2021, 'E_PROD', 'SUGARCANE', 'IND');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (198, 3.1000, 2021, 'E_YIELD', 'SUGARCANE', 'IND');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (199, 2420.0000, 2022, 'E_AREA', 'SUGARCANE', 'IND');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (200, 7744.0000, 2022, 'E_PROD', 'SUGARCANE', 'IND');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (201, 3.2000, 2022, 'E_YIELD', 'SUGARCANE', 'IND');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (202, 2200.0000, 2020, 'E_AREA', 'WHEAT', 'IND');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (203, 5500.0000, 2020, 'E_PROD', 'WHEAT', 'IND');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (204, 2.5000, 2020, 'E_YIELD', 'WHEAT', 'IND');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (205, 2210.0000, 2021, 'E_AREA', 'WHEAT', 'IND');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (206, 5746.0000, 2021, 'E_PROD', 'WHEAT', 'IND');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (207, 2.6000, 2021, 'E_YIELD', 'WHEAT', 'IND');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (208, 2220.0000, 2022, 'E_AREA', 'WHEAT', 'IND');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (209, 5994.0000, 2022, 'E_PROD', 'WHEAT', 'IND');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (210, 2.7000, 2022, 'E_YIELD', 'WHEAT', 'IND');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (211, 41000.0000, 2020, 'E_STOCK', 'CATTLE', 'KEN');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (212, 41250.0000, 2021, 'E_STOCK', 'CATTLE', 'KEN');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (213, 41500.0000, 2022, 'E_STOCK', 'CATTLE', 'KEN');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (214, 42000.0000, 2020, 'E_STOCK', 'CHICKENS', 'KEN');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (215, 42250.0000, 2021, 'E_STOCK', 'CHICKENS', 'KEN');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (216, 42500.0000, 2022, 'E_STOCK', 'CHICKENS', 'KEN');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (217, 4300.0000, 2020, 'E_AREA', 'COFFEE', 'KEN');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (218, 20425.0000, 2020, 'E_PROD', 'COFFEE', 'KEN');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (219, 4.7500, 2020, 'E_YIELD', 'COFFEE', 'KEN');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (220, 4310.0000, 2021, 'E_AREA', 'COFFEE', 'KEN');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (221, 20903.5000, 2021, 'E_PROD', 'COFFEE', 'KEN');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (222, 4.8500, 2021, 'E_YIELD', 'COFFEE', 'KEN');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (223, 4320.0000, 2022, 'E_AREA', 'COFFEE', 'KEN');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (224, 21384.0000, 2022, 'E_PROD', 'COFFEE', 'KEN');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (225, 4.9500, 2022, 'E_YIELD', 'COFFEE', 'KEN');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (226, 4100.0000, 2020, 'E_AREA', 'MAIZE', 'KEN');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (227, 17425.0000, 2020, 'E_PROD', 'MAIZE', 'KEN');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (228, 4.2500, 2020, 'E_YIELD', 'MAIZE', 'KEN');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (229, 4110.0000, 2021, 'E_AREA', 'MAIZE', 'KEN');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (230, 17878.5000, 2021, 'E_PROD', 'MAIZE', 'KEN');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (231, 4.3500, 2021, 'E_YIELD', 'MAIZE', 'KEN');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (232, 4120.0000, 2022, 'E_AREA', 'MAIZE', 'KEN');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (234, 4.4500, 2022, 'E_YIELD', 'MAIZE', 'KEN');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (235, 4400.0000, 2020, 'E_AREA', 'SUGARCANE', 'KEN');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (236, 22000.0000, 2020, 'E_PROD', 'SUGARCANE', 'KEN');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (237, 5.0000, 2020, 'E_YIELD', 'SUGARCANE', 'KEN');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (238, 4410.0000, 2021, 'E_AREA', 'SUGARCANE', 'KEN');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (239, 22491.0000, 2021, 'E_PROD', 'SUGARCANE', 'KEN');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (240, 5.1000, 2021, 'E_YIELD', 'SUGARCANE', 'KEN');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (241, 4420.0000, 2022, 'E_AREA', 'SUGARCANE', 'KEN');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (242, 22984.0000, 2022, 'E_PROD', 'SUGARCANE', 'KEN');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (243, 5.2000, 2022, 'E_YIELD', 'SUGARCANE', 'KEN');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (244, 4200.0000, 2020, 'E_AREA', 'WHEAT', 'KEN');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (245, 18900.0000, 2020, 'E_PROD', 'WHEAT', 'KEN');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (246, 4.5000, 2020, 'E_YIELD', 'WHEAT', 'KEN');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (247, 4210.0000, 2021, 'E_AREA', 'WHEAT', 'KEN');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (248, 19366.0000, 2021, 'E_PROD', 'WHEAT', 'KEN');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (249, 4.6000, 2021, 'E_YIELD', 'WHEAT', 'KEN');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (250, 4220.0000, 2022, 'E_AREA', 'WHEAT', 'KEN');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (251, 19834.0000, 2022, 'E_PROD', 'WHEAT', 'KEN');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (252, 4.7000, 2022, 'E_YIELD', 'WHEAT', 'KEN');
INSERT INTO public.observation (obs_id, value, year, element_code, item_code, country_code) VALUES (233, 19200.0000, 2022, 'E_PROD', 'MAIZE', 'KEN');


--
-- Data for Name: satellite_result; Type: TABLE DATA; Schema: public; Owner: -
--

INSERT INTO public.satellite_result (srid, retrieved_at, unit, satellite_area, year, item_code, country_code) VALUES (1, '2026-10-23 00:00:00', 'ha', 6174.0000, 2020, 'COFFEE', 'ARG');
INSERT INTO public.satellite_result (srid, retrieved_at, unit, satellite_area, year, item_code, country_code) VALUES (2, '2026-10-23 00:00:00', 'ha', 6183.8000, 2021, 'COFFEE', 'ARG');
INSERT INTO public.satellite_result (srid, retrieved_at, unit, satellite_area, year, item_code, country_code) VALUES (3, '2026-10-23 00:00:00', 'ha', 6193.6000, 2022, 'COFFEE', 'ARG');
INSERT INTO public.satellite_result (srid, retrieved_at, unit, satellite_area, year, item_code, country_code) VALUES (4, '2026-10-23 00:00:00', 'ha', 5978.0000, 2020, 'MAIZE', 'ARG');
INSERT INTO public.satellite_result (srid, retrieved_at, unit, satellite_area, year, item_code, country_code) VALUES (5, '2026-10-23 00:00:00', 'ha', 5987.8000, 2021, 'MAIZE', 'ARG');
INSERT INTO public.satellite_result (srid, retrieved_at, unit, satellite_area, year, item_code, country_code) VALUES (6, '2026-10-23 00:00:00', 'ha', 5997.6000, 2022, 'MAIZE', 'ARG');
INSERT INTO public.satellite_result (srid, retrieved_at, unit, satellite_area, year, item_code, country_code) VALUES (7, '2026-10-23 00:00:00', 'ha', 6272.0000, 2020, 'SUGARCANE', 'ARG');
INSERT INTO public.satellite_result (srid, retrieved_at, unit, satellite_area, year, item_code, country_code) VALUES (8, '2026-10-23 00:00:00', 'ha', 6281.8000, 2021, 'SUGARCANE', 'ARG');
INSERT INTO public.satellite_result (srid, retrieved_at, unit, satellite_area, year, item_code, country_code) VALUES (9, '2026-10-23 00:00:00', 'ha', 6291.6000, 2022, 'SUGARCANE', 'ARG');
INSERT INTO public.satellite_result (srid, retrieved_at, unit, satellite_area, year, item_code, country_code) VALUES (10, '2026-10-23 00:00:00', 'ha', 6076.0000, 2020, 'WHEAT', 'ARG');
INSERT INTO public.satellite_result (srid, retrieved_at, unit, satellite_area, year, item_code, country_code) VALUES (11, '2026-10-23 00:00:00', 'ha', 6085.8000, 2021, 'WHEAT', 'ARG');
INSERT INTO public.satellite_result (srid, retrieved_at, unit, satellite_area, year, item_code, country_code) VALUES (12, '2026-10-23 00:00:00', 'ha', 6095.6000, 2022, 'WHEAT', 'ARG');
INSERT INTO public.satellite_result (srid, retrieved_at, unit, satellite_area, year, item_code, country_code) VALUES (13, '2026-10-23 00:00:00', 'ha', 5194.0000, 2020, 'COFFEE', 'BRA');
INSERT INTO public.satellite_result (srid, retrieved_at, unit, satellite_area, year, item_code, country_code) VALUES (14, '2026-10-23 00:00:00', 'ha', 5203.8000, 2021, 'COFFEE', 'BRA');
INSERT INTO public.satellite_result (srid, retrieved_at, unit, satellite_area, year, item_code, country_code) VALUES (15, '2026-10-23 00:00:00', 'ha', 5213.6000, 2022, 'COFFEE', 'BRA');
INSERT INTO public.satellite_result (srid, retrieved_at, unit, satellite_area, year, item_code, country_code) VALUES (16, '2026-10-23 00:00:00', 'ha', 4998.0000, 2020, 'MAIZE', 'BRA');
INSERT INTO public.satellite_result (srid, retrieved_at, unit, satellite_area, year, item_code, country_code) VALUES (17, '2026-10-23 00:00:00', 'ha', 5007.8000, 2021, 'MAIZE', 'BRA');
INSERT INTO public.satellite_result (srid, retrieved_at, unit, satellite_area, year, item_code, country_code) VALUES (18, '2026-10-23 00:00:00', 'ha', 5017.6000, 2022, 'MAIZE', 'BRA');
INSERT INTO public.satellite_result (srid, retrieved_at, unit, satellite_area, year, item_code, country_code) VALUES (19, '2026-10-23 00:00:00', 'ha', 5292.0000, 2020, 'SUGARCANE', 'BRA');
INSERT INTO public.satellite_result (srid, retrieved_at, unit, satellite_area, year, item_code, country_code) VALUES (20, '2026-10-23 00:00:00', 'ha', 5301.8000, 2021, 'SUGARCANE', 'BRA');
INSERT INTO public.satellite_result (srid, retrieved_at, unit, satellite_area, year, item_code, country_code) VALUES (21, '2026-10-23 00:00:00', 'ha', 5311.6000, 2022, 'SUGARCANE', 'BRA');
INSERT INTO public.satellite_result (srid, retrieved_at, unit, satellite_area, year, item_code, country_code) VALUES (22, '2026-10-23 00:00:00', 'ha', 5096.0000, 2020, 'WHEAT', 'BRA');
INSERT INTO public.satellite_result (srid, retrieved_at, unit, satellite_area, year, item_code, country_code) VALUES (23, '2026-10-23 00:00:00', 'ha', 5105.8000, 2021, 'WHEAT', 'BRA');
INSERT INTO public.satellite_result (srid, retrieved_at, unit, satellite_area, year, item_code, country_code) VALUES (24, '2026-10-23 00:00:00', 'ha', 5115.6000, 2022, 'WHEAT', 'BRA');
INSERT INTO public.satellite_result (srid, retrieved_at, unit, satellite_area, year, item_code, country_code) VALUES (25, '2026-10-23 00:00:00', 'ha', 1274.0000, 2020, 'COFFEE', 'CAN');
INSERT INTO public.satellite_result (srid, retrieved_at, unit, satellite_area, year, item_code, country_code) VALUES (26, '2026-10-23 00:00:00', 'ha', 1283.8000, 2021, 'COFFEE', 'CAN');
INSERT INTO public.satellite_result (srid, retrieved_at, unit, satellite_area, year, item_code, country_code) VALUES (27, '2026-10-23 00:00:00', 'ha', 1293.6000, 2022, 'COFFEE', 'CAN');
INSERT INTO public.satellite_result (srid, retrieved_at, unit, satellite_area, year, item_code, country_code) VALUES (28, '2026-10-23 00:00:00', 'ha', 1078.0000, 2020, 'MAIZE', 'CAN');
INSERT INTO public.satellite_result (srid, retrieved_at, unit, satellite_area, year, item_code, country_code) VALUES (29, '2026-10-23 00:00:00', 'ha', 1087.8000, 2021, 'MAIZE', 'CAN');
INSERT INTO public.satellite_result (srid, retrieved_at, unit, satellite_area, year, item_code, country_code) VALUES (30, '2026-10-23 00:00:00', 'ha', 1097.6000, 2022, 'MAIZE', 'CAN');
INSERT INTO public.satellite_result (srid, retrieved_at, unit, satellite_area, year, item_code, country_code) VALUES (31, '2026-10-23 00:00:00', 'ha', 1372.0000, 2020, 'SUGARCANE', 'CAN');
INSERT INTO public.satellite_result (srid, retrieved_at, unit, satellite_area, year, item_code, country_code) VALUES (32, '2026-10-23 00:00:00', 'ha', 1381.8000, 2021, 'SUGARCANE', 'CAN');
INSERT INTO public.satellite_result (srid, retrieved_at, unit, satellite_area, year, item_code, country_code) VALUES (33, '2026-10-23 00:00:00', 'ha', 1391.6000, 2022, 'SUGARCANE', 'CAN');
INSERT INTO public.satellite_result (srid, retrieved_at, unit, satellite_area, year, item_code, country_code) VALUES (34, '2026-10-23 00:00:00', 'ha', 1176.0000, 2020, 'WHEAT', 'CAN');
INSERT INTO public.satellite_result (srid, retrieved_at, unit, satellite_area, year, item_code, country_code) VALUES (35, '2026-10-23 00:00:00', 'ha', 1185.8000, 2021, 'WHEAT', 'CAN');
INSERT INTO public.satellite_result (srid, retrieved_at, unit, satellite_area, year, item_code, country_code) VALUES (36, '2026-10-23 00:00:00', 'ha', 1195.6000, 2022, 'WHEAT', 'CAN');
INSERT INTO public.satellite_result (srid, retrieved_at, unit, satellite_area, year, item_code, country_code) VALUES (37, '2026-10-23 00:00:00', 'ha', 3234.0000, 2020, 'COFFEE', 'CHN');
INSERT INTO public.satellite_result (srid, retrieved_at, unit, satellite_area, year, item_code, country_code) VALUES (38, '2026-10-23 00:00:00', 'ha', 3243.8000, 2021, 'COFFEE', 'CHN');
INSERT INTO public.satellite_result (srid, retrieved_at, unit, satellite_area, year, item_code, country_code) VALUES (39, '2026-10-23 00:00:00', 'ha', 3253.6000, 2022, 'COFFEE', 'CHN');
INSERT INTO public.satellite_result (srid, retrieved_at, unit, satellite_area, year, item_code, country_code) VALUES (40, '2026-10-23 00:00:00', 'ha', 3038.0000, 2020, 'MAIZE', 'CHN');
INSERT INTO public.satellite_result (srid, retrieved_at, unit, satellite_area, year, item_code, country_code) VALUES (41, '2026-10-23 00:00:00', 'ha', 3047.8000, 2021, 'MAIZE', 'CHN');
INSERT INTO public.satellite_result (srid, retrieved_at, unit, satellite_area, year, item_code, country_code) VALUES (42, '2026-10-23 00:00:00', 'ha', 3057.6000, 2022, 'MAIZE', 'CHN');
INSERT INTO public.satellite_result (srid, retrieved_at, unit, satellite_area, year, item_code, country_code) VALUES (43, '2026-10-23 00:00:00', 'ha', 3332.0000, 2020, 'SUGARCANE', 'CHN');
INSERT INTO public.satellite_result (srid, retrieved_at, unit, satellite_area, year, item_code, country_code) VALUES (44, '2026-10-23 00:00:00', 'ha', 3341.8000, 2021, 'SUGARCANE', 'CHN');
INSERT INTO public.satellite_result (srid, retrieved_at, unit, satellite_area, year, item_code, country_code) VALUES (45, '2026-10-23 00:00:00', 'ha', 3351.6000, 2022, 'SUGARCANE', 'CHN');
INSERT INTO public.satellite_result (srid, retrieved_at, unit, satellite_area, year, item_code, country_code) VALUES (46, '2026-10-23 00:00:00', 'ha', 3136.0000, 2020, 'WHEAT', 'CHN');
INSERT INTO public.satellite_result (srid, retrieved_at, unit, satellite_area, year, item_code, country_code) VALUES (47, '2026-10-23 00:00:00', 'ha', 3145.8000, 2021, 'WHEAT', 'CHN');
INSERT INTO public.satellite_result (srid, retrieved_at, unit, satellite_area, year, item_code, country_code) VALUES (48, '2026-10-23 00:00:00', 'ha', 3155.6000, 2022, 'WHEAT', 'CHN');
INSERT INTO public.satellite_result (srid, retrieved_at, unit, satellite_area, year, item_code, country_code) VALUES (49, '2026-10-23 00:00:00', 'ha', 2254.0000, 2020, 'COFFEE', 'IND');
INSERT INTO public.satellite_result (srid, retrieved_at, unit, satellite_area, year, item_code, country_code) VALUES (50, '2026-10-23 00:00:00', 'ha', 2263.8000, 2021, 'COFFEE', 'IND');
INSERT INTO public.satellite_result (srid, retrieved_at, unit, satellite_area, year, item_code, country_code) VALUES (51, '2026-10-23 00:00:00', 'ha', 2273.6000, 2022, 'COFFEE', 'IND');
INSERT INTO public.satellite_result (srid, retrieved_at, unit, satellite_area, year, item_code, country_code) VALUES (52, '2026-10-23 00:00:00', 'ha', 2058.0000, 2020, 'MAIZE', 'IND');
INSERT INTO public.satellite_result (srid, retrieved_at, unit, satellite_area, year, item_code, country_code) VALUES (53, '2026-10-23 00:00:00', 'ha', 2067.8000, 2021, 'MAIZE', 'IND');
INSERT INTO public.satellite_result (srid, retrieved_at, unit, satellite_area, year, item_code, country_code) VALUES (54, '2026-10-23 00:00:00', 'ha', 2077.6000, 2022, 'MAIZE', 'IND');
INSERT INTO public.satellite_result (srid, retrieved_at, unit, satellite_area, year, item_code, country_code) VALUES (55, '2026-10-23 00:00:00', 'ha', 2352.0000, 2020, 'SUGARCANE', 'IND');
INSERT INTO public.satellite_result (srid, retrieved_at, unit, satellite_area, year, item_code, country_code) VALUES (56, '2026-10-23 00:00:00', 'ha', 2361.8000, 2021, 'SUGARCANE', 'IND');
INSERT INTO public.satellite_result (srid, retrieved_at, unit, satellite_area, year, item_code, country_code) VALUES (57, '2026-10-23 00:00:00', 'ha', 2371.6000, 2022, 'SUGARCANE', 'IND');
INSERT INTO public.satellite_result (srid, retrieved_at, unit, satellite_area, year, item_code, country_code) VALUES (58, '2026-10-23 00:00:00', 'ha', 2156.0000, 2020, 'WHEAT', 'IND');
INSERT INTO public.satellite_result (srid, retrieved_at, unit, satellite_area, year, item_code, country_code) VALUES (59, '2026-10-23 00:00:00', 'ha', 2165.8000, 2021, 'WHEAT', 'IND');
INSERT INTO public.satellite_result (srid, retrieved_at, unit, satellite_area, year, item_code, country_code) VALUES (60, '2026-10-23 00:00:00', 'ha', 2175.6000, 2022, 'WHEAT', 'IND');
INSERT INTO public.satellite_result (srid, retrieved_at, unit, satellite_area, year, item_code, country_code) VALUES (61, '2026-10-23 00:00:00', 'ha', 4214.0000, 2020, 'COFFEE', 'KEN');
INSERT INTO public.satellite_result (srid, retrieved_at, unit, satellite_area, year, item_code, country_code) VALUES (62, '2026-10-23 00:00:00', 'ha', 4223.8000, 2021, 'COFFEE', 'KEN');
INSERT INTO public.satellite_result (srid, retrieved_at, unit, satellite_area, year, item_code, country_code) VALUES (63, '2026-10-23 00:00:00', 'ha', 4233.6000, 2022, 'COFFEE', 'KEN');
INSERT INTO public.satellite_result (srid, retrieved_at, unit, satellite_area, year, item_code, country_code) VALUES (64, '2026-10-23 00:00:00', 'ha', 4018.0000, 2020, 'MAIZE', 'KEN');
INSERT INTO public.satellite_result (srid, retrieved_at, unit, satellite_area, year, item_code, country_code) VALUES (65, '2026-10-23 00:00:00', 'ha', 4027.8000, 2021, 'MAIZE', 'KEN');
INSERT INTO public.satellite_result (srid, retrieved_at, unit, satellite_area, year, item_code, country_code) VALUES (66, '2026-10-23 00:00:00', 'ha', 4037.6000, 2022, 'MAIZE', 'KEN');
INSERT INTO public.satellite_result (srid, retrieved_at, unit, satellite_area, year, item_code, country_code) VALUES (67, '2026-10-23 00:00:00', 'ha', 4312.0000, 2020, 'SUGARCANE', 'KEN');
INSERT INTO public.satellite_result (srid, retrieved_at, unit, satellite_area, year, item_code, country_code) VALUES (68, '2026-10-23 00:00:00', 'ha', 4321.8000, 2021, 'SUGARCANE', 'KEN');
INSERT INTO public.satellite_result (srid, retrieved_at, unit, satellite_area, year, item_code, country_code) VALUES (69, '2026-10-23 00:00:00', 'ha', 4331.6000, 2022, 'SUGARCANE', 'KEN');
INSERT INTO public.satellite_result (srid, retrieved_at, unit, satellite_area, year, item_code, country_code) VALUES (70, '2026-10-23 00:00:00', 'ha', 4116.0000, 2020, 'WHEAT', 'KEN');
INSERT INTO public.satellite_result (srid, retrieved_at, unit, satellite_area, year, item_code, country_code) VALUES (71, '2026-10-23 00:00:00', 'ha', 4125.8000, 2021, 'WHEAT', 'KEN');
INSERT INTO public.satellite_result (srid, retrieved_at, unit, satellite_area, year, item_code, country_code) VALUES (72, '2026-10-23 00:00:00', 'ha', 4135.6000, 2022, 'WHEAT', 'KEN');


--
-- PostgreSQL database dump complete
--

\unrestrict rvDxRG8IaRbEJE3ayunhA5SHsC7tKqBi7Ei5k5KUf8DNc4H3AFIuTchFh5LihqL

