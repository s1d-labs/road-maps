"""What this family scrapes: public road maps as line geometry, for placing road tenders on the road they name.

- road-maps-drrp: the District Rural Road Plan of PMGSY (every rural road in 29 states: road code, name, category, owner, district
  and block, 2021). The government viewer (geosadak-pmgsy.nic.in) is offline; Esri India's Living Atlas serves the same layer as a
  public ArcGIS map service with no login.
- road-maps-pmgsy3: PMGSY-III proposal alignments (2019-2021): work name, core network code, proposed length, year and batch.

One queue item "count" asks the layer for its size and queues the pages; a page is 2000 features by object id. Files are gzipped
GeoJSON in the bucket. The service is not geo-blocked, so GitHub runners do the work with no proxy.

Road networks with road codes and chainage (2026-11-13), so a tender for "km 12-18 of SH-45" can be cut out of the right road. The
layer list with fields, counts and licences: road-site/data/road_networks.md in the investigations repo.
- road-maps-tn: Tamil Nadu TNGIS WFS (NH, SH, MDR, ODR, rural and village roads with road numbers). GitHub runners, no proxy.
- road-maps-nhai: NHAI Datalake WFS (NH network, project alignments with old and new NH numbers and chainage, toll plazas).
- DIRECT projects (not in the pool, worked by a worker on dev-vps-3 in Mumbai with the server token): state GIS servers that may refuse
  foreign IPs. This keeps the hub's shared Mumbai proxies free. One project per server, one worker, a pause of 2 s or more:
  road-maps-ap-rb (APSAC: SH/MDR/ODR with start and end chainage, NH, SH and MDR works with km ranges), road-maps-bihar-rcd (Bihar
  RCD: NH with old and new NH number, SH, MDR, all RCD roads with section start/end and length), road-maps-ka (KSRSAC KGIS: NH, SH,
  MDR, AH, expressways with the road number; RDPR rural roads with the village/ODR/MDR road number and length), road-maps-bharatmaps
  (NIC Bharatmaps: national highways 2012 with old and new NH numbers, state highways), road-maps-wris (India-WRIS: NH, SH and
  expressways with type and number, old numbering), road-maps-tg-rb (Telangana TGRAC: road id with start and end chainage),
  road-maps-hr-pwd (Haryana PWD B&R), road-maps-mh-wardha (MRSAC Wardha works roads with ODR/VR numbers), road-maps-nhai.
Pages of dense state layers are small (APSAC: 100 features is about 29 MB of Esri JSON). "fmt": "json" stores Esri JSON, which
older ArcGIS servers answer more reliably than GeoJSON. "verify": false only where the server's certificate fails (marked
tls_unverified in the records)."""
import json
import re
import time
from pathlib import Path

FAMILY = json.loads((Path(__file__).parent / "scrape.json").read_text())["family"]
ESRI_IN = "https://livingatlas.esri.in/server1/rest/services/PMGSY"
LAYERS = [
    ("drrp", f"{ESRI_IN}/IN_DRRP_Road_2021/MapServer/0", "PMGSY District Rural Road Plan: every rural road as a line (Esri India mirror, 2021)"),
    ("pmgsy3", f"{ESRI_IN}/IN_PMSGY_Proposals_2021/MapServer/0", "PMGSY-III proposal alignments 2019-2021 as lines (Esri India mirror)"),
]

PROJECTS = [
    {
        "name": f"{FAMILY}-{name}",
        "title": title,
        "task": "arcgis",
        "target": "livingatlas.esri.in",
        "env": {},
        "probe": None,
        "unit_label": "page of 2000 features", "record_label": "page",
        "items": [{"key": "count", "payload": {"url": url, "name": name, "oid": "objectid", "size": 2000}}],
        "workers": 3,
        "delay_ms": 1000,
    }
    for name, url, title in LAYERS
]

# Esri India's "Road_Centerline_Bharatmala": 28,374 NH/SH lines with rdcodeprm/rdcodesec. The item terms limit offline export; the
# owner decided on 2026-11-13 that personal and team use is fine ("use everything").
LA = "https://livingatlas.esri.in/server/rest/services"
PROJECTS += [{
    "name": f"{FAMILY}-bharatmala", "title": "National and state highways with road codes (Esri India Bharatmala road network)",
    "task": "arcgis", "target": "livingatlas.esri.in", "env": {}, "probe": None,
    "unit_label": "page of 2000 features", "record_label": "page",
    "items": [{"key": "count", "payload": {"url": f"{LA}/Road_Network/Road_Centerline_Bharatmala/MapServer/0", "name": "bharatmala", "size": 2000}}],
    "workers": 1, "delay_ms": 1000,
}]

APSAC = "https://apsac.ap.gov.in/gisserver/rest/services"
AP_RB = f"{APSAC}/Gatishakti/Roads_Buildings/MapServer"
APRDC = f"{APSAC}/INFRASTRUCTURE/APRDC_layers/MapServer"
BIHAR = "https://gisserver.bihar.gov.in/arcgis/rest/services/RCD_DEPT"
KGIS = "https://kgis.ksrsac.in/kgismaps1/rest/services"
NIC = "https://mapservice.gov.in/mapserviceserv176/rest/services/NightLightData/NLT2012/MapServer"
WRIS = "https://arc.indiawris.gov.in/server/rest/services"

# name, title, target host, delay ms, page size, extra payload, layers [(layer name, url)]
DIRECT = [
    ("ap-rb", "Andhra Pradesh R&B roads with chainage and SH/MDR works (APSAC)", "apsac.ap.gov.in", 3000, 100, {"fmt": "json"}, [
        ("ap-nh", f"{AP_RB}/11"), ("ap-sh", f"{AP_RB}/12"), ("ap-mdr", f"{AP_RB}/13"), ("ap-odr", f"{AP_RB}/14"),
        ("ap-sh-pm-works", f"{APRDC}/0"), ("ap-mdr-sr-works", f"{APRDC}/1"), ("ap-sh-ur-works", f"{APRDC}/2"),
        ("ap-mdr-ur-works", f"{APRDC}/3"), ("ap-sh-aprdc", f"{APRDC}/5"), ("ap-mdr-aprdc", f"{APRDC}/6"), ("ap-odr-aprdc", f"{APRDC}/7")]),
    ("bihar-rcd", "Bihar RCD roads: NH (old and new number), SH, MDR, all RCD roads with section start and end", "gisserver.bihar.gov.in",
     2000, 200, {"fmt": "json"}, [
        ("br-nh", f"{BIHAR}/NHRoads/MapServer/0"), ("br-sh", f"{BIHAR}/SHRoads/MapServer/0"), ("br-mdr", f"{BIHAR}/MDR/MapServer/0"),
        ("br-rcd-roads", f"{BIHAR}/ROAD_BIHAR/MapServer/0"), ("br-expressway", f"{BIHAR}/ExpressWay/MapServer/0"),
        ("br-rcplwea", f"{BIHAR}/RCPLWEA/MapServer/0")]),
    ("ka", "Karnataka roads with road numbers: NH, SH, MDR, AH, expressways (PM Gati Shakti) and RDPR rural roads (KSRSAC KGIS)",
     "kgis.ksrsac.in", 2000, 1000, {"fmt": "json"}, [
        ("ka-ah", f"{KGIS}/PMGatiShakthi/PMGatiShakthi/MapServer/8"), ("ka-expressway", f"{KGIS}/PMGatiShakthi/PMGatiShakthi/MapServer/9"),
        ("ka-nh", f"{KGIS}/PMGatiShakthi/PMGatiShakthi/MapServer/10"), ("ka-sh", f"{KGIS}/PMGatiShakthi/PMGatiShakthi/MapServer/11"),
        ("ka-mdr", f"{KGIS}/PMGatiShakthi/PMGatiShakthi/MapServer/12"), ("ka-rdpr", f"{KGIS}/RDPR/KRRDA_Roads/MapServer/0")]),
    ("bharatmaps", "National highways 2012 with old and new NH numbers, and state highways (NIC Bharatmaps)", "mapservice.gov.in",
     2000, 500, {"fmt": "json", "verify": False}, [("nic-nh-2012", f"{NIC}/3"), ("nic-sh-2012", f"{NIC}/4")]),
    ("wris", "National and state highways, expressways and multilane roads with type and number (India-WRIS)", "arc.indiawris.gov.in",
     2000, 1000, {"fmt": "json"}, [
        ("wris-highways", f"{WRIS}/Common/Administrative_WRP/MapServer/8"),     # layers 7 and 8 are the same 8,076 lines
        ("wris-multilane", f"{WRIS}/DataDownload/Transportation_Layer/MapServer/2")]),
]
PROJECTS += [
    {
        "name": f"{FAMILY}-{name}", "title": title, "task": "arcgis", "target": target, "env": {}, "probe": None, "pool": False,
        "unit_label": f"page of up to {size} features", "record_label": "page",
        "items": [{"key": f"count-{layer}", "payload": {"url": url, "name": layer, "size": size, **extra}} for layer, url in layers],
        "workers": 1, "delay_ms": delay,
    }
    for name, title, target, delay, size, extra, layers in DIRECT
]

TGRAC = "https://tgrac.telangana.gov.in/arcgis/rest/services"
DIRECT_TG = ("tg-rb", "Telangana roads with road id and start and end chainage: R&B and PR network, NH, SH, MDR, ODR, lane details (TGRAC)",
             "tgrac.telangana.gov.in", 2000, 1000, {"fmt": "json"}, [
                 ("tg-road-from-to", f"{TGRAC}/RnB_Folder/RnB_Query/MapServer/0"), ("tg-road-network", f"{TGRAC}/RnB_Folder/RnB_Query/MapServer/1"),
                 ("tg-rb-lanes", f"{TGRAC}/RnB_Folder/RnB_Query/MapServer/2"), ("tg-nh", f"{TGRAC}/RnB_Folder/RnB_Roads/MapServer/1"),
                 ("tg-sh", f"{TGRAC}/RnB_Folder/RnB_Roads/MapServer/3"), ("tg-mdr", f"{TGRAC}/RnB_Folder/RnB_Roads/MapServer/4"),
                 ("tg-odr", f"{TGRAC}/RnB_Folder/RnB_Roads/MapServer/5"), ("tg-rb-lanes-2", f"{TGRAC}/RnB_Folder/RnB_Roads/MapServer/12")])
# Haryana: PWD B&R roads (HSAC, PM Gati Shakti service) and the "Mharisadak_Staging" layer (117,130 roads of all owners, road_catog
# free text). Mharisadak fields hold user login ids (ur_id) and officers' phone numbers and email (*_dlp): stored, never shown.
DIRECT_HR = ("hr-pwd", "Haryana roads: PWD B&R roads and the Mharisadak road register of all owners (HSAC)", "hsacggm.in", 2000, 1000,
             {"fmt": "json"}, [("hr-pwd-roads", "https://hsacggm.in/server/rest/services/PMGatiShakti/Haryana_Roads/MapServer/0"),
                               ("hr-mharisadak", "https://hsacggm.in/server/rest/services/Mharisadak_Staging/mharisadak_roads/MapServer/0")])
# Maharashtra: the only open coded road layer found is the Wardha district works layer (ODR/VR numbers, PWD code) on MRSAC.
DIRECT_MH = ("mh-wardha", "Maharashtra (Wardha district) roads with ODR/VR number and PWD road code (MRSAC)", "gsc.mrsac.org.in", 2000, 1000,
             {"fmt": "json"}, [("mh-wardha-roads", "https://gsc.mrsac.org.in/server/rest/services/mhuid/Works_Department/MapServer/12")])
PROJECTS += [
    {
        "name": f"{FAMILY}-{name}", "title": title, "task": "arcgis", "target": target, "env": {}, "probe": None, "pool": False,
        "unit_label": f"page of up to {size} features", "record_label": "page",
        "items": [{"key": f"count-{layer}", "payload": {"url": url, "name": layer, "size": size, **extra}} for layer, url in layers],
        "workers": 1, "delay_ms": delay,
    }
    for name, title, target, delay, size, extra, layers in [DIRECT_TG, DIRECT_HR, DIRECT_MH]
]

# Tamil Nadu: TNGIS WFS (GeoServer). The layers have no primary key, so pages are sorted by tngis_id (tnrd: id). TNGIS answers
# GitHub runners abroad (civic-officials uses it the same way), so this project is in the pool with no proxy.
TNGIS = "https://tngis.tn.gov.in/tngismaps/wfs"
TN_LAYERS = [
    ("tn-sh", "generic_viewer:state_highways", "tngis_id ASC,object_id ASC"),
    ("tn-mdr", "generic_viewer:major_district_roads", "tngis_id ASC,object_id ASC"),
    ("tn-nh", "generic_viewer:national_highways", "tngis_id ASC,object_id ASC"),
    ("tn-odr", "generic_viewer:other_district_roads", "tngis_id ASC,object_id ASC"),
    ("tn-rural-roads", "tnrd:roads", "id ASC"),
    ("tn-village-roads", "generic_viewer:village_roads", "tngis_id ASC,object_id ASC"),
]
PROJECTS += [{
    "name": f"{FAMILY}-tn", "title": "Tamil Nadu roads with road numbers: NH, SH, MDR, ODR, rural and village roads (TNGIS WFS)",
    "task": "wfs", "target": "tngis.tn.gov.in", "env": {}, "probe": None,
    "unit_label": "page of 500 features", "record_label": "page",
    "items": [{"key": f"count-{name}", "payload": {"url": TNGIS, "type": t, "name": name, "size": 500, "sort": sort}} for name, t, sort in TN_LAYERS],
    "workers": 1, "delay_ms": 2000,
}]

# NHAI Datalake GeoServer WFS (open, no login): the NH network, project alignments with old and new NH numbers and chainage, toll
# plazas, corridors, and accident stretches with start and end chainage. Not tested from abroad, so DIRECT (dev-vps-3).
NHAI = "https://datalakew.nhai.gov.in/geoserver/NHAI/ows"
NHAI_LAYERS = ["nh_network_of_india_new", "india_nh", "toll_plaza", "upc_based_allignment_of_nhai_projects", "upc_wise_alignments_layers",
               "adv_nhai_alignments_layers", "adv_upc_wise_alignments_layers", "bharatmala_corridors", "national_corridors",
               "economic_corridors", "morth_link_projects", "nhai_link_projects", "nhidcl_link_projects", "wayside_amenities",
               "traffic_survey", "Distress_Bridges", "RoadAccident_GIS_Layer"]
PROJECTS += [{
    "name": f"{FAMILY}-nhai", "title": "NHAI Datalake: NH network, project alignments with NH numbers and chainage, toll plazas (WFS)",
    "task": "wfs", "target": "datalakew.nhai.gov.in", "env": {}, "probe": None, "pool": False,
    "unit_label": "page of 500 features", "record_label": "page",
    "items": [{"key": f"count-nhai-{t.lower().replace('_', '-')}", "payload": {"url": NHAI, "type": f"NHAI:{t}", "name": f"nhai-{t.lower().replace('_', '-')}",
                                                                             "size": 500}} for t in NHAI_LAYERS],
    "workers": 1, "delay_ms": 2000,
}]
# Added 2026-11-13 (owner: "download everything"): accident spots, land plots (owner names, survey numbers: stored, never shown),
# and attribute-only copies of three layers whose stored geometry makes the server fail (java.io.IOException). The attribute
# "ae/ie" cannot be requested (the slash breaks the server), so it is left out; start/end lat-long and chainage are kept.
NHAI_ATTR = {
    "NSV_Distress_Data_WMS": "id,objectid,fid_1,start_lat,start_lon,end_lat,end_lon,condition,start_chai,unnamed__6,unnamed__7,color,upc,category,unnamed__8,shape_leng",
    "upc_wise_alignments_layers": "id,upc,length,lane,concession,scheme,mode,piu,ro,state,phase,lane_2,project_ty,project_na,current_st,starting_l,end_latitu,start_long,end_long,nh_new,alignment_id,green_brown_field,parliaments_name",
    "adv_nhai_alignments_layers": "id,upc,length,lane,concession,scheme,mode,piu,ro,state,phase,lane_2,project_ty,project_na,current_st,starting_l,end_latitu,start_long,end_long,nh_new,alignment_id,green_brown_field,parliaments_name,adv_total_capital_cost,adv_cumphysical_progress_tilllastmonth,adv_cumfinancial_progress_tilllastmonth,adv_project_name,adv_lanes,adv_mode,adv_ro_contact_no,adv_pd_contact_no,drone_video_name,adv_appointed_date,adv_scheduled_completion_date,adv_length,loa_date,district_name,adv_pkg_name,nsv_availability",
}
PROJECTS[-1]["items"] += [
    {"key": f"count-nhai-{t.lower().replace('_', '-')}", "payload": {"url": NHAI, "type": f"NHAI:{t}", "name": f"nhai-{t.lower().replace('_', '-')}", "size": 500}}
    for t in ["RoadAccident_Spot_GIS_Layer", "Land_Arbitration_Plot_Layer"]
] + [
    {"key": f"count-nhai-{t.lower().replace('_', '-')}-attrs", "payload": {"url": NHAI, "type": f"NHAI:{t}", "name": f"nhai-{t.lower().replace('_', '-')}-attrs",
                                                                          "size": 500, "sort": "id ASC", "props": props}}
    for t, props in NHAI_ATTR.items()
]

# Kerala: the state GIS hosts do not answer dev-vps-3 (no route / 403 / timeout). One GET per host page from a GitHub runner abroad.
KERALA = ["https://opensdi.kerala.gov.in/", "https://opensdi.kerala.gov.in/api/v2/datasets?page_size=100",
          "https://opensdi.kerala.gov.in/geoserver/ows?service=WFS&version=2.0.0&request=GetCapabilities",
          "https://ksdi.kerala.gov.in/", "https://ksdi.kerala.gov.in/geoserver/ows?service=WFS&request=GetCapabilities",
          "https://geoportal.kerala.gov.in/", "https://geoportal.kerala.gov.in/geoserver/ows?service=WFS&request=GetCapabilities",
          "https://gis.kerala.gov.in/", "https://gis.kerala.gov.in/arcgis/rest/services?f=json", "https://maps.kerala.gov.in/",
          "http://103.35.198.65:8181/kpwd.gis/", "https://keralapwd.gov.in/", "https://www.ksrec.kerala.gov.in/"]
PROJECTS += [{
    "name": f"{FAMILY}-kerala-probe", "title": "Kerala GIS hosts: reachability check from a GitHub runner (one GET each)",
    "task": "probe", "target": "kerala.gov.in", "env": {}, "probe": None,
    "unit_label": "page", "record_label": "check",
    "items": [{"key": f"k{i:02d}", "payload": {"url": u}} for i, u in enumerate(KERALA)],
    "workers": 1, "delay_ms": 2000,
}]

# Maharashtra road register as a map (2026-11-13, lane P): MRSAC's "smart village" transport layer is the state's Road Development
# Plan 2001-21 network: 367,028 road segments in 34 districts, each with the plan road number (DP_01_21: SH-204, MDR-147, ODR-72,
# VR-122), SRIMS code, PMGSY code, from and to places, total length and chainage. Open, no token (the admin2019/Hosted services need a
# token and are not used). Also the habitation points of the same service, and the MH-UID PWD and gram panchayat road works (Wardha).
MRSAC = "https://gsc.mrsac.org.in/server/rest/services"
DIRECT_MH_SV = ("mh-sv", "Maharashtra road register: Road Development Plan 2001-21 road numbers, from and to places, lengths (MRSAC smart village)",
                "gsc.mrsac.org.in", 2000, 1000, {"fmt": "json"}, [
                    ("mh-sv-transport", f"{MRSAC}/smart_village/sv_trans_hab/MapServer/0"),
                    ("mh-sv-habitation", f"{MRSAC}/smart_village/sv_trans_hab/MapServer/1"),
                    ("mh-uid-pwd-roads", f"{MRSAC}/mhuid/Public_Works_Division/MapServer/4"),
                    ("mh-uid-gp-roads", f"{MRSAC}/mhuid/Village_Panchayat_Department/MapServer/10")])
PROJECTS += [
    {
        "name": f"{FAMILY}-{name}", "title": title, "task": "arcgis", "target": target, "env": {}, "probe": None, "pool": False,
        "unit_label": f"page of up to {size} features", "record_label": "page",
        "items": [{"key": f"count-{layer}", "payload": {"url": url, "name": layer, "size": size, **extra}} for layer, url in layers],
        "workers": 1, "delay_ms": delay,
    }
    for name, title, target, delay, size, extra, layers in [DIRECT_MH_SV]
]

# Road registers published as documents (task "docs"): listing pages are kept, their documents (PDF, XLS) go to the bucket with the
# row title, and on GitHub runners the PDF text is kept beside each PDF. Maharashtra PWD (S3WaaS site, files on cdnbbsr.s3waas.gov.in):
# every document and publication list (English and Marathi), incl. the region lists of roads and bridges, the Amritkal Road
# Development Plan 2025-2047, and the government resolutions that move roads between classes (VR-370 into MDR-84).
MH_PWD = "https://pwd.maharashtra.gov.in"
MH_DOCS = r"cdnbbsr\.s3waas\.gov\.in/.*\.(pdf|xlsx?|csv|zip|docx?)$"
MH_FOLLOW = r"/(en/)?(documents|publications|document-category|publication-type|publication)/"
PROJECTS += [{
    "name": f"{FAMILY}-mh-pwd-docs", "title": "Maharashtra PWD documents: lists of roads, road development plans, road class resolutions",
    "task": "docs", "target": "pwd.maharashtra.gov.in", "env": {}, "probe": None,
    "unit_label": "page or document", "record_label": "page or document",
    "items": [{"key": "p-" + k, "payload": {"kind": "page", "url": f"{MH_PWD}/{path}", "docs": MH_DOCS, "follow": MH_FOLLOW, "depth": 25,
                                             "set": "mh-pwd"}}
              for k, path in [("en-road-bridges", "en/document-category/road-bridges/"), ("mr-road-bridges", "document-category/road-bridges/"),
                              ("en-documents", "en/documents/"), ("mr-documents", "documents/"),
                              ("en-publications", "en/publications/"), ("mr-publications", "publications/"),
                              ("en-rdp", "en/publication-type/road-development-plan/"), ("mr-rdp", "publication-type/road-development-plan/")]],
    "workers": 1, "delay_ms": 2000,
}]

# Road registers of the next states with coded tenders (Odisha, Himachal, Uttar Pradesh, West Bengal; lane P 2026-11-13).
# Odisha Works: every R&B division page lists its roads (name, km, class totals). Himachal PWD: SH and MDR list, NH list.
# GitHub runners got no answer from any of these four hosts (ConnectTimeout, 2026-11-13), so they are DIRECT: worked on dev-vps-3
# (Mumbai), which reaches works.odisha.gov.in and hppwd.hp.gov.in. uppwd.gov.in and pwd.wb.gov.in answer neither (kept, not worked).
DOCS_ANY = r"\.(pdf|xlsx?|csv|zip|docx?)$"
REG_SITES = [
    ("od-works-docs", "Odisha Works Department: road lists of every R&B circle and division", "works.odisha.gov.in",
     [("dpir", "https://works.odisha.gov.in/en/design-planning-and-investigation-roads-wing")],
     r"/design-planning-and-investigation-roads-wing/", 3),
    ("hp-pwd-docs", "Himachal PWD: state highways and major district roads, national highways", "hppwd.hp.gov.in",
     [("sh-mdr", "https://hppwd.hp.gov.in/sh-and-mdrs"), ("nh", "https://hppwd.hp.gov.in/national-highways-1"),
      ("works", "https://hppwd.hp.gov.in/works"), ("schemes", "https://hppwd.hp.gov.in/schemes")], r"/(sh-and-mdrs|national-highways|works)", 1),
    ("up-pwd-docs", "Uttar Pradesh PWD: road pages and documents (a try from GitHub runners)", "uppwd.gov.in",
     [("home", "https://uppwd.gov.in/")], r"(?i)(road|sadak|marg|highway|network|core|inventory|list|page)", 2),
    ("wb-pwd-docs", "West Bengal PWD: road pages and documents (a try from GitHub runners)", "pwd.wb.gov.in",
     [("home", "https://pwd.wb.gov.in/")], r"(?i)(road|highway|network|inventory|list|division)", 2),
]
PROJECTS += [{
    "name": f"{FAMILY}-{name}", "title": title, "task": "docs", "target": host, "env": {}, "probe": None,
    "unit_label": "page or document", "record_label": "page or document", "pool": False,
    "items": [{"key": f"p-{k}", "payload": {"kind": "page", "url": u, "docs": DOCS_ANY, "follow": follow, "depth": depth, "set": name}}
              for k, u in starts],
    "workers": 1, "delay_ms": 2000,
} for name, title, host, starts, follow, depth in REG_SITES]

# Community lists that copy the official state highway and district road numbers with their ends (OSM wiki: ODbL; Wikipedia:
# CC BY-SA). Raw wikitext, one file per page. Used only where no official list answers; every row keeps its source.
WIKI_PAGES = [
    ("osm-in-roads-odisha", "https://wiki.openstreetmap.org/w/index.php?title=India:Roads/Odisha&action=raw"),
    ("osm-rajasthan-mdr", "https://wiki.openstreetmap.org/w/index.php?title=Rajasthan-MDR&action=raw"),
    ("osm-in-roads", "https://wiki.openstreetmap.org/w/index.php?title=India:Roads&action=raw"),
] + [(f"osm-roads-{s.lower().replace(' ', '-')}", f"https://wiki.openstreetmap.org/w/index.php?title=India/Roads/{s.replace(' ', '_')}&action=raw")
     for s in ["Odisha", "Uttar Pradesh", "Rajasthan", "Maharashtra", "Himachal Pradesh", "West Bengal", "Uttarakhand", "Punjab",
               "Jharkhand", "Haryana"]] + [(f"wp-sh-{s.lower().replace(' ', '-')}", f"https://en.wikipedia.org/w/index.php?title=List_of_state_highways_in_{s.replace(' ', '_')}&action=raw")
     for s in ["Maharashtra", "Uttar Pradesh", "Odisha", "Rajasthan", "Himachal Pradesh", "West Bengal", "Uttarakhand", "Punjab, India",
               "Jharkhand", "Haryana", "Madhya Pradesh", "Gujarat", "Karnataka", "Kerala", "Tamil Nadu", "Andhra Pradesh", "Telangana",
               "Bihar", "Assam", "Chhattisgarh", "Goa"]]
PROJECTS += [{
    "name": f"{FAMILY}-wiki-lists", "title": "State highway and district road lists from Wikipedia and the OSM wiki (raw wikitext)",
    "task": "docs", "target": "wikipedia.org", "env": {}, "probe": None,
    "unit_label": "page", "record_label": "page",
    "items": [{"key": f"f-{k}", "payload": {"kind": "file", "url": u, "title": k, "set": "wiki"}} for k, u in WIKI_PAGES],
    "workers": 1, "delay_ms": 2000,
}]

PROBES = [{"name": f"{FAMILY}:livingatlas.esri.in", "url": f"{ESRI_IN}/IN_DRRP_Road_2021/MapServer/0?f=json", "expect": "District Rural Road"}]

# Old official road registers that are offline now, read from the Internet Archive (lane Y, 2026-11-14). One CDX query per old
# state PWD / road agency host (domain match: every sub-host); kept are road lists, road registers and network documents (PDF,
# XLS, DOC, CSV) and HTML pages whose address names a road list. Tender notices, NITs, results, staff orders and pictures are
# skipped. Each kept address: its newest archived 200 copy, raw (id_). GitHub runners (archive.org answers them; PDF text beside
# each PDF). CDX answers are kept in the bucket (cdx/), so the next query for the same host is not needed.
WAYBACK_KEEP = (r"\.(pdf|xlsx?|csv|docx?)(\?|$)"     # every document of these offline sites (names are often only numbers: NH.pdf)
                r"|(road[_ -]?list|list[_ -]?of[_ -]?roads|state[_ -]?highways?|statehighway|(?<![a-z])(sh|mdr|odr)(?![a-z])"
                r"|road[_ -]?length|road[_ -]?network|road[_ -]?inventory|highway[_ -]?list|road[_ -]?register|master)")
WAYBACK_SKIP = (r"(tender|tennot|/nit|nit[_ -]|e-?nit|\bbids?\b|biddoc|bid[_ -]?doc|corrigend|notice|advt|advertis|result|recruit"
                r"|transfer|posting|seniority|gradation|salary|pension|gpf|ltc|leave|tel[_ -]?dir|e-?mail|rti[_ -]?act|/sor/|addendum|boq|rfp|reoi|\beoi\b|pre-?bid|achal|sampatti|/career|immovable|property[_ -]?return|/search\?|[?&]q="
                r"|photo|gallery|\.(jpe?g|png|gif|bmp|css|js|ico|zip|rar|exe|mp4)(\?|$))")
WAYBACK_HOSTS = [   # (set, host): state PWD, road development corporation and road agency sites, old and new names
    ("up", "uppwd.up.nic.in"), ("up", "uppwd.gov.in"), ("up", "uppwd.nic.in"),     # upeida.up.gov.in: live site, news and land files
    ("wb", "wbpwd.gov.in"), ("wb", "pwd.wb.gov.in"), ("wb", "wbpwd.nic.in"), ("wb", "wbhdcl.gov.in"),
    ("rj", "pwd.rajasthan.gov.in"), ("rj", "rajpwd.nic.in"), ("rj", "pwdraj.nic.in"), ("rj", "rsrdc.rajasthan.gov.in"),
    ("mp", "mppwd.gov.in"), ("mp", "mppwd.nic.in"), ("mp", "mprdc.gov.in"), ("mp", "mprdc.nic.in"),
    ("gj", "rnbgujarat.org"), ("gj", "roadsandbuildings.gujarat.gov.in"), ("gj", "rnb.gujarat.gov.in"), ("gj", "gsrdc.gujarat.gov.in"),
    ("ka", "kpwd.kar.nic.in"), ("ka", "pwd.karnataka.gov.in"), ("ka", "kpwd.karnataka.gov.in"), ("ka", "kshipkar.org"),
    ("ka", "krdcl.karnataka.gov.in"),
]
PROJECTS += [{
    "name": f"{FAMILY}-wayback-registers", "title": "Old state PWD road registers from the Internet Archive (UP, WB, Rajasthan, MP, Gujarat, Karnataka)",
    "task": "docs", "target": "web.archive.org", "env": {}, "probe": None,
    "unit_label": "archive query or document", "record_label": "archive query or document", "pool": False,   # DIRECT (2026-11-14):
    # two workers on dev-vps-3 (~/.config/road-site/direct_run.sh); pool jobs started before a push keep the old checkout for hours
    "items": [{"key": "f-uppwd-sh-road-list", "payload": {"kind": "cdx", "url": "uppwd.up.nic.in/pdf/SH_Road_List.pdf", "match": "exact",
                                                          "keep": "", "skip": "", "set": "up"}}]
             + [{"key": f"c-{st}-{h}", "payload": {"kind": "cdx", "url": h, "match": "domain", "keep": WAYBACK_KEEP, "skip": WAYBACK_SKIP,
                                                   "set": st}} for st, h in WAYBACK_HOSTS],
    "workers": 2, "delay_ms": 4000,
}]

# OSM wiki road pages under their real titles (lane Y): the guessed "India/Roads/<state>" titles answer 404 (only Odisha exists), so
# the wiki's own title lists name the pages to copy (raw wikitext).
OSM_API = "https://wiki.openstreetmap.org/w/api.php"
OSM_ROADS = r"(road|highway|\bMDR\b|\bSH\b|\bNH\b|-MDR|-SH|expressway)"
PROJECTS[-2]["items"] += [{"key": f"m-{k}", "payload": {"kind": "mwlist", "api": OSM_API, "prefix": pre, "ns": 0, "keep": OSM_ROADS,
                                                       "set": "wiki"}}
                          for k, pre in [("india-colon", "India:"), ("india-slash", "India/"), ("wikiproject-india", "WikiProject India")]]
assert PROJECTS[-2]["name"].endswith("wiki-lists")

# Kerala GIS hosts again, this time through the hub's Mumbai proxies (lane Y): they did not answer dev-vps-3 or GitHub runners.
PROJECTS += [{
    "name": f"{FAMILY}-kerala-proxy", "title": "Kerala GIS hosts: reachability check through an Indian proxy (one GET each)",
    "task": "probe", "target": "kerala.gov.in", "env": {}, "probe": None, "proxy": "IN",
    "unit_label": "page", "record_label": "check",
    "items": [{"key": f"k{i:02d}", "payload": {"url": u}} for i, u in enumerate(KERALA + [
        "https://klrams.kerala.gov.in/", "https://keralapwd.gov.in/klrams/", "https://iroads.kerala.gov.in/",
        "https://opensdi.kerala.gov.in/geoserver/wfs?service=WFS&version=1.0.0&request=GetCapabilities"])],
    "workers": 1, "delay_ms": 2000,
}]

# The OSM wiki keeps the state lists under "<State>-SH" / "<State>-MDR" titles ("India:Roads/<State>" only redirects there): one title
# list per state prefix, keeping the road-class pages.
OSM_STATES = ["Andhra Pradesh", "Arunachal Pradesh", "Assam", "Bihar", "Chhattisgarh", "Goa", "Gujarat", "Haryana", "Himachal Pradesh",
              "Jharkhand", "Karnataka", "Kerala", "Madhya Pradesh", "Maharashtra", "Manipur", "Meghalaya", "Mizoram", "Nagaland",
              "Odisha", "Orissa", "Punjab", "Rajasthan", "Sikkim", "Tamil Nadu", "Telangana", "Tripura", "Uttar Pradesh", "Uttarakhand",
              "West Bengal", "Jammu and Kashmir", "Delhi", "Puducherry"]
PROJECTS[-3]["items"] += [{"key": f"m-st-{st.lower().replace(' ', '-')}", "payload": {"kind": "mwlist", "api": OSM_API, "prefix": f"{st}", "ns": 0,
                                                                                    "keep": r"-(SH|MDR|ODR|NH|SH-list|Roads?)\b", "set": "wiki"}}
                          for st in OSM_STATES]
assert PROJECTS[-3]["name"].endswith("wiki-lists")

# Kerala PWD dashboard asset lists (roads per division and category, 2024), linked from the OSM wiki Kerala-MDR page as Internet
# Archive copies; the live dashboard does not answer (lane Y).
PROJECTS[[p["name"] for p in PROJECTS].index(f"{FAMILY}-wayback-registers")]["items"] += [
    {"key": "c-kl-pwd-dashboard", "payload": {"kind": "cdx", "url": "keralapwd.gov.in:8080/pwddashboard/assetresponse.jsp", "match": "prefix",
                                              "keep": "", "skip": "", "set": "kl"}},
    {"key": "c-kl-pwd-dashboard-80", "payload": {"kind": "cdx", "url": "keralapwd.gov.in/pwddashboard/", "match": "prefix",
                                                 "keep": r"assetresponse|asset|road", "skip": "", "set": "kl"}},
    {"key": "c-kl-pwd-domain", "payload": {"kind": "cdx", "url": "keralapwd.gov.in", "match": "domain",
                                           "keep": r"assetresponse|pwddashboard|road[_ -]?list|list[_ -]?of[_ -]?roads|\b(mdr|sh|odr)\b|register|inventory",
                                           "skip": WAYBACK_SKIP, "set": "kl"}}]

# Lane C2 (2026-11-14, owner: "find more state road layers ... download GIS points using API"). New open ArcGIS layers found by a
# scan of state GIS servers (all DIRECT on dev-vps-3, one worker, 2-3 s pause; GitHub runners were not tried on these hosts):
# - Jharkhand JSAC (stategis.jharkhand.gov.in): NH (NH_CODE, NH_NAME, lanes, length), SH (SH_NAME "SH7", length), district roads
#   (468, no code filled), PMGSY roads (11,729: core network road number T01/L021, PLAN_RD_ID, ER_ID, road name, block, district).
#   The village road (140,608) and other road (40,297) layers have empty code and name fields: not copied.
# - Madhya Pradesh RAMS (rams.mp.gov.in): "SearchAllRoad", every PWD/MPRDC road segment (11,718) with road number, category,
#   start and end place names, chainage from/to, division; and the NH layer (96). road-works-mp-rams (lane W) holds the SH and MDR
#   layers; its offset paging of SearchAllRoad failed. SearchAllRoad also gives a different count on each call (11,718, 559, 546)
#   and fails ranges, so the same road join is read from the BRIDGE service (layer 1, a stable 11,718), paged by object id.
#   Broken certificate chain: verify off.
# - Bihar RCD OPRMC roads (1,000 MDR/SH with section start/end, division) and Indo-Nepal border roads (19); Bihar RWD village roads
#   (90,050 PMGSY DRRP lines, 1,837 of them with the PMGSY package id).
# - Andhra Pradesh Panchayat Raj PMGSY core network (16,435 lines: core network number T03, DRRP id, road name, length).
PROJECTS += [
    {
        "name": f"{FAMILY}-{name}", "title": title, "task": "arcgis", "target": target, "env": {}, "probe": None, "pool": False,
        "unit_label": f"page of up to {size} features", "record_label": "page",
        "items": [{"key": f"count-{layer}", "payload": {"url": url, "name": layer, "size": size, **extra}} for layer, url in layers],
        "workers": 1, "delay_ms": delay,
    }
    for name, title, target, delay, size, extra, layers in [
        ("jh", "Jharkhand roads: NH, SH, district roads and PMGSY roads with core network numbers (JSAC)", "stategis.jharkhand.gov.in",
         2000, 1000, {"fmt": "json"}, [
             ("jh-nh", "https://stategis.jharkhand.gov.in/arcgis/rest/services/JSAC/Transportation_Infra/MapServer/2"),
             ("jh-sh", "https://stategis.jharkhand.gov.in/arcgis/rest/services/JSAC/Transportation_Infra/MapServer/3"),
             ("jh-dr", "https://stategis.jharkhand.gov.in/arcgis/rest/services/JSAC/Transportation_Infra/MapServer/4"),
             ("jh-pmgsy", "https://stategis.jharkhand.gov.in/arcgis/rest/services/JSAC/PMGSY/MapServer/1")]),
        ("mp-rams", "Madhya Pradesh: every PWD and MPRDC road segment with road number, ends and chainage; NH (MPRDC RAMS)",
         "rams.mp.gov.in", 3000, 500, {"fmt": "json", "verify": False}, [
             ("mp-all-roads", "https://rams.mp.gov.in/arcgis/rest/services/mprams/BRIDGE/MapServer/1"),
             ("mp-nh", "https://rams.mp.gov.in/arcgis/rest/services/mprams_additional_layer/NH/MapServer/0")]),
    ]
]
_ix = {p["name"]: i for i, p in enumerate(PROJECTS)}
PROJECTS[_ix[f"{FAMILY}-bihar-rcd"]]["items"] += [
    {"key": f"count-{layer}", "payload": {"url": url, "name": layer, "size": 200, "fmt": "json"}} for layer, url in [
        ("br-oprmc", f"{BIHAR}/OPRMC_Roads/MapServer/0"), ("br-indo-nepal", f"{BIHAR}/INDO_NEPAL_ROADS/MapServer/0"),
        ("br-rwd-village", "https://gisserver.bihar.gov.in/arcgis/rest/services/RWD/Village_Road/MapServer/0")]]
PROJECTS[_ix[f"{FAMILY}-ap-rb"]]["items"] += [
    {"key": "count-ap-pr-core-network", "payload": {"url": f"{APSAC}/Gatishakti/PachayatRaj/MapServer/4", "name": "ap-pr-core-network",
                                                    "size": 100, "fmt": "json"}}]

# Road layers that a public compiler (ramSeraph, github.com/ramSeraph/indian_transport, CC0 compilation with the government source
# named) already pulled from servers that now need a token or do not answer: Survey of India roads (indiamaps.gov.in: road name,
# class, number), NIC Bharatmaps street map roads (NAME, ROAD_CODE, CLASS, NH_no), PMGSY open data (core network candidates with
# CN_NUMBER per DRRP road, PMGSY-I/II/III and RCPLWEA proposals with work name, year and batch), GatiShakti MoRTH NH and toll plazas,
# AMRUT and NUIS urban road centre lines (road name, ward). Task "release": the files byte for byte, in parts of 200 MB.
GH_REL = "https://github.com/ramSeraph/indian_transport/releases/download"
RELEASE_FILES = [
    ("soi-roads", "SOI_Roads.geojsonl.7z", "Survey of India FinalRoad_App MapServer/0 (indiamaps.gov.in)"),
    ("soi-roads", "SOI_Bridges.geojsonl.7z", "Survey of India (indiamaps.gov.in)"),
    ("soi-roads", "SOI_Tolls.geojsonl.7z", "Survey of India (indiamaps.gov.in)"),
    ("nic-roads", "NIC_Roads.geojsonl.7z", "NIC Bharatmaps StreetMap MapServer/1080-1114 (mapservice.gov.in)"),
    ("nic-roads", "NIC_Roads.parquet.meta.json", "NIC Bharatmaps"),
    ("pmgsy-roads", "pmgsy_roads_candidates.geojsonl.7z", "PMGSY GeoSadak open data 2022 (core network candidates)"),
    ("pmgsy-roads", "pmgsy_roads_proposals_i.geojsonl.7z", "PMGSY GeoSadak open data 2022 (PMGSY-I proposals)"),
    ("pmgsy-roads", "pmgsy_roads_proposals_ii.geojsonl.7z", "PMGSY GeoSadak open data 2022 (PMGSY-II proposals)"),
    ("pmgsy-roads", "pmgsy_roads_proposals_iii.geojsonl.7z", "PMGSY GeoSadak open data 2022 (PMGSY-III proposals)"),
    ("pmgsy-roads", "pmgsy_roads_proposals_rcplwea.geojsonl.7z", "PMGSY GeoSadak open data 2022 (RCPLWEA proposals)"),
    ("morth-roads", "GatiShakti_MORTH_National_Highways.geojsonl.7z", "PM GatiShakti MoRTH national highways"),
    ("morth-roads", "GatiShakti_MORTH_Toll_Plazas.geojsonl.7z", "PM GatiShakti MoRTH toll plazas"),
    ("urban-roads", "AMRUT_Road_CLines.geojsonl.7z", "AMRUT road centre lines (Bhuvan)"),
    ("urban-roads", "Bhuvan_NUIS_Urban_Roads.geojsonl.7z", "NUIS urban roads (Bhuvan)"),
]
PROJECTS += [{
    "name": f"{FAMILY}-compiled", "title": "Compiled public road layers: Survey of India roads, NIC street roads, PMGSY open data, AMRUT urban roads (ramSeraph releases)",
    "task": "release", "target": "github.com", "env": {}, "probe": None, "pool": False,
    "unit_label": "file", "record_label": "file",
    "items": [{"key": f"r-{tag}-{f.split('.')[0].lower()}{'-meta' if f.endswith('.json') else ''}",
               "payload": {"url": f"{GH_REL}/{tag}/{f}", "name": tag, "file": f, "source": src}} for tag, f, src in RELEASE_FILES],
    "workers": 1, "delay_ms": 2000,
}]

# PMGSY habitations as points (lane C2): 1,084,173 rural habitations with name, 2011 population, district, block and the PMGSY ids
# (Esri India mirror of the PMGSY data, same server as road-maps-drrp; answers GitHub runners). PMGSY titles name habitations
# ("T05 to Bhaluadih"); the gazetteer has census/LGD villages, not these hamlets.
PROJECTS += [{
    "name": f"{FAMILY}-pmgsy-hab", "title": "PMGSY rural habitations 2021 as points: name, population, district, block (Esri India mirror)",
    "task": "arcgis", "target": "livingatlas.esri.in", "env": {}, "probe": None,
    "unit_label": "page of 2000 features", "record_label": "page",
    "items": [{"key": "count", "payload": {"url": f"{ESRI_IN}/IN_Habitation_2021/MapServer/0", "name": "pmgsy-hab", "size": 2000}}],
    "workers": 2, "delay_ms": 1000,
}]

# PMGSY GeoSadak Open Data (lane C2, 2026-12-17): the live government GIS of PMGSY moved to pmgsygeosadak.dord.gov.in (the old
# geosadak-pmgsy.nic.in does not resolve). Citizen Section -> Open Data gives one shapefile zip per state and layer under the
# Government Open Data License ("PMGSY Rural Connectivity Dataset", /MsFiles/TnC.html): POST /OpenData/DownloadShapefile with
# states, layers and the form's anti-forgery token; the page's captcha is checked in the browser only and is not sent. Layers:
# habitations (HAB_ID, name, population), DRRP roads (ER_ID, DRRP road code, category, name, owner), core network candidates and
# PMGSY-I/II/III/IV and PM-JANMAN proposals (MRL_ID, CN_CODE, work name, length, year, batch). Files are dated in the zip (6-11 Dec
# 2026 on the first check); Bihar DRRP is 87 MB (93,229 roads); a state without a layer gives a zip with an empty shapefile.
# This is the current copy; road-maps-compiled holds a 2022 copy of five of these layers. India-only: Indian proxies. Keys carry
# the month, so running Setup in a later month queues a new copy (stored under geosadak/<month>/).
GEOSADAK = "https://pmgsygeosadak.dord.gov.in"
GEOSADAK_STATES = ["AndhraPradesh", "ArunachalPradesh", "Assam", "Bihar", "Chhattisgarh", "Gujarat", "Haryana", "HimachalPradesh",
                   "JammuAndKashmir", "Jharkhand", "Karnataka", "Kerala", "Ladakh", "MadhyaPradesh", "Maharashtra", "Manipur", "Meghalaya",
                   "Mizoram", "Nagaland", "Odisha", "Punjab", "Rajasthan", "Sikkim", "Tamilnadu", "Telangana", "Tripura", "Uttarakhand",
                   "UttarPradesh", "WestBengal"]          # /OpenData/getAllStates, 2026-12-17
GEOSADAK_LAYERS = ["Habitation", "Proposal PM-JANMAN", "Proposal PMGSY-I", "Proposal PMGSY-II", "Proposal PMGSY-III",
                   "Proposal PMGSY-IV", "Road(Candidate)", "Road(DRRP)"]          # /OpenData/getAllLayers, 2026-12-17
GEOSADAK_MONTH = time.strftime("%Y-%m")


def geosadak_file(layer, state):
    """Road(DRRP), Bihar -> Road_DRRP_Bihar.zip (the server's own name is Road_DRRP_Bihar.zip too)."""
    return re.sub(r"[^A-Za-z0-9-]+", "_", layer).strip("_") + f"_{state}.zip"


_GS_SRC = "PMGSY GeoSadak Open Data (pmgsygeosadak.dord.gov.in/OpenData), Government Open Data License"
PROJECTS += [{
    "name": f"{FAMILY}-geosadak", "title": "PMGSY GeoSadak open data (live): habitations, DRRP roads, core network candidates, PMGSY-I..IV and PM-JANMAN proposals per state (shapefiles)",
    "task": "release", "target": "pmgsygeosadak.dord.gov.in", "env": {}, "probe": f"{FAMILY}:pmgsygeosadak.dord.gov.in", "proxy": "IN",
    "unit_label": "file", "record_label": "file",
    "items": [{"key": f"gs-{GEOSADAK_MONTH}-{geosadak_file(ly, st)[:-4].lower()}",
               "payload": {"url": f"{GEOSADAK}/OpenData/DownloadShapefile", "form_page": f"{GEOSADAK}/OpenData",
                           "form": {"states": st, "layers": ly}, "magic": "PK",
                           "name": f"geosadak/{GEOSADAK_MONTH}", "file": geosadak_file(ly, st), "source": _GS_SRC}}
              for st in GEOSADAK_STATES for ly in GEOSADAK_LAYERS]
             + [{"key": f"gs-{GEOSADAK_MONTH}-{f.split('.')[0].lower()}",
                 "payload": {"url": f"{GEOSADAK}/MsFiles/{f}", "name": f"geosadak/{GEOSADAK_MONTH}", "file": f, "source": _GS_SRC}}
                for f in ("MasterData.xls", "LayerDetails.pdf", "TnC.html")],
    "workers": 1, "delay_ms": 3000,
}]
PROBES += [{"name": f"{FAMILY}:pmgsygeosadak.dord.gov.in", "url": f"{GEOSADAK}/OpenData/getAllLayers", "expect": "Road(DRRP)", "proxy": "IN"}]
