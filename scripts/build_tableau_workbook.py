"""Build dashboard/dashboard.twbx from dashboard/dashboard_data.csv.

A .twbx is a zip with the workbook XML (.twb) and the data file inside.
The workbook has 7 worksheets (one per metric) and one dashboard for Chleo.
Open it in Tableau Desktop or Tableau Public to edit the layout or publish.
"""
from __future__ import annotations

import uuid
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape, quoteattr

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "dashboard" / "dashboard_data.csv"
OUT = ROOT / "dashboard" / "dashboard.twbx"
DS = "federated.fellwerk01"
CORAL, GREY, TEAL = "#D9603F", "#8A96A3", "#00968A"

COLUMNS = [  # name, tableau datatype, remote-type, role, type
    ("chart", "string", 129, "dimension", "nominal"),
    ("item", "string", 129, "dimension", "nominal"),
    ("sort_order", "integer", 20, "measure", "quantitative"),
    ("value", "real", 5, "measure", "quantitative"),
    ("unit", "string", 129, "dimension", "nominal"),
    ("data_label", "string", 129, "dimension", "nominal"),
    ("source", "string", 129, "dimension", "nominal"),
]

# worksheet name (= title shown on the dashboard), chart filter, mark, orientation, colour
SHEETS = [
    ("KPIs: where Fellwerk loses capacity every year", "kpi", "Text", "text", CORAL),
    ("1. Empty slots cost EUR 260k a year (lost revenue by salon, EUR)", "lost_revenue_by_salon", "Bar", "horizontal", CORAL),
    ("2. The risk score finds the no-shows (% no-show by predicted risk)", "no_show_by_risk_group", "Bar", "horizontal", TEAL),
    ("3. Saturdays overflow, Tuesdays sit idle (% of groomer time booked)", "utilisation_by_weekday", "Bar", "vertical", CORAL),
    ("4. 22% of messages arrive when salons are closed (by hour)", "messages_by_hour", "Bar", "vertical", GREY),
    ("5. Where customers write to us (messages per year)", "messages_by_channel", "Bar", "horizontal", GREY),
    ("6. Berlin has more dogs every year (registered dogs, REAL data)", "berlin_dogs", "Line", "vertical", GREY),
]


def f(col: str, deriv: str = "none", kind: str = "nk") -> str:
    return f"[{DS}].[{deriv}:{col}:{kind}]"


OBJ = "dashboard_data.csv_5F1E2D3C4B5A69788796A5B4C3D2E1F0"
HYPER_NAME = "Data/Extracts/dashboard_data.hyper"


def datasource_xml() -> str:
    """Datasource in the Tableau 2024 object-model format, with a packaged Hyper extract
    (Tableau Public only publishes workbooks whose data is an extract)."""
    cols = "".join(
        f"<column datatype='{dt}' name='{n}' ordinal='{i}' />" for i, (n, dt, *_r) in enumerate(COLUMNS))
    cols_block = f"<columns character-set='UTF-8' header='yes' locale='en_US' separator=','>{cols}</columns>"
    relation_attrs = "connection='textscan.fellwerk01' name='dashboard_data.csv' table='[dashboard_data#csv]' type='table'"
    oid = f"<_.fcp.ObjectModelEncapsulateLegacy.true...object-id>[{OBJ}]</_.fcp.ObjectModelEncapsulateLegacy.true...object-id>"

    def meta(parent: str, extract: bool) -> str:
        out = []
        for i, (n, dt, rt, role, _t) in enumerate(COLUMNS):
            agg = "Sum" if role == "measure" else "Count"
            fam = "<family>dashboard_data.csv</family>" if extract else ""
            out.append(f"""
            <metadata-record class='column'>
              <remote-name>{n}</remote-name>
              <remote-type>{rt}</remote-type>
              <local-name>[{n}]</local-name>
              <parent-name>[{parent}]</parent-name>
              <remote-alias>{n}</remote-alias>
              <ordinal>{i}</ordinal>{fam}
              <local-type>{dt}</local-type>
              <aggregation>{agg}</aggregation>
              <contains-null>true</contains-null>
              {oid}
            </metadata-record>""")
        return "".join(out)

    capability = """
          <metadata-record class='capability'>
            <remote-name />
            <remote-type>0</remote-type>
            <parent-name>[dashboard_data.csv]</parent-name>
            <remote-alias />
            <aggregation>Count</aggregation>
            <contains-null>true</contains-null>
            <attributes>
              <attribute datatype='string' name='character-set'>&quot;UTF-8&quot;</attribute>
              <attribute datatype='string' name='collation'>&quot;en_US&quot;</attribute>
              <attribute datatype='string' name='field-delimiter'>&quot;,&quot;</attribute>
              <attribute datatype='string' name='header-row'>&quot;true&quot;</attribute>
              <attribute datatype='string' name='locale'>&quot;en_US&quot;</attribute>
              <attribute datatype='string' name='single-char'>&quot;&quot;</attribute>
            </attributes>
          </metadata-record>"""
    top_cols = "".join(
        f"<column datatype='{dt}' name='[{n}]' role='{role}' type='{t}' />" for n, dt, _rt, role, t in COLUMNS)
    return f"""
    <datasource caption='dashboard_data' inline='true' name='{DS}' version='18.1'>
      <connection class='federated'>
        <named-connections>
          <named-connection caption='dashboard_data' name='textscan.fellwerk01'>
            <connection class='textscan' directory='Data/dashboard' filename='dashboard_data.csv' password='' server='' />
          </named-connection>
        </named-connections>
        <_.fcp.ObjectModelEncapsulateLegacy.false...relation {relation_attrs}>{cols_block}</_.fcp.ObjectModelEncapsulateLegacy.false...relation>
        <_.fcp.ObjectModelEncapsulateLegacy.true...relation {relation_attrs}>{cols_block}</_.fcp.ObjectModelEncapsulateLegacy.true...relation>
        <metadata-records>{capability}{meta("dashboard_data.csv", False)}
        </metadata-records>
      </connection>
      <aliases enabled='yes' />
      {top_cols}
      <_.fcp.ObjectModelTableType.true...column caption='dashboard_data.csv' datatype='table' name='[__tableau_internal_object_id__].[{OBJ}]' role='measure' type='quantitative' />
      <extract _.fcp.ObjectModelExtractV2.true...object-id='' _.fcp.VConnDownstreamExtractsWithWarnings.true...user-specific='false' count='-1' enabled='true' units='records'>
        <connection access_mode='readonly' author-locale='en_US' class='hyper' dbname='{HYPER_NAME}' default-settings='hyper' schema='Extract' sslmode='' tablename='Extract' update-time='11/30/2026 04:30:00 PM' username='tableau_internal_user'>
          <_.fcp.ObjectModelEncapsulateLegacy.false...relation name='Extract' table='[Extract].[Extract]' type='table' />
          <_.fcp.ObjectModelEncapsulateLegacy.true...relation name='Extract' table='[Extract].[Extract]' type='table' />
          <metadata-records>{meta("Extract", True)}
          </metadata-records>
        </connection>
      </extract>
      <layout _.fcp.SchemaViewerObjectModel.false...dim-percentage='0.5' _.fcp.SchemaViewerObjectModel.false...measure-percentage='0.4' dim-ordering='alphabetic' measure-ordering='alphabetic' show-structure='true' />
      <_.fcp.ObjectModelEncapsulateLegacy.true...object-graph>
        <objects>
          <object caption='dashboard_data.csv' id='{OBJ}'>
            <properties context=''>
              <relation {relation_attrs}>{cols_block}</relation>
            </properties>
            <properties context='extract'>
              <relation name='Extract' table='[Extract].[Extract]' type='table' />
            </properties>
          </object>
        </objects>
      </_.fcp.ObjectModelEncapsulateLegacy.true...object-graph>
    </datasource>"""


def build_hyper(path: Path) -> None:
    """Write the extract: schema Extract, table Extract, same columns as the CSV."""
    import csv
    from tableauhyperapi import (Connection, CreateMode, HyperProcess, Inserter, SqlType,
                                 TableDefinition, TableName, Telemetry)
    types = {"string": SqlType.text(), "integer": SqlType.big_int(), "real": SqlType.double()}
    table = TableDefinition(TableName("Extract", "Extract"),
                            [TableDefinition.Column(n, types[dt]) for n, dt, *_r in COLUMNS])
    rows = []
    for r in csv.DictReader(open(DATA, encoding="utf-8")):
        rows.append([int(r[n]) if dt == "integer" else float(r[n]) if dt == "real" else r[n]
                     for n, dt, *_r in COLUMNS])
    with HyperProcess(Telemetry.DO_NOT_SEND_USAGE_DATA_TO_TABLEAU) as hp:
        with Connection(hp.endpoint, str(path), CreateMode.CREATE_AND_REPLACE) as con:
            con.catalog.create_schema("Extract")
            con.catalog.create_table(table)
            with Inserter(con, table) as ins:
                ins.add_rows(rows)
                ins.execute()


def deps() -> str:
    c = {n: (dt, role, t) for n, dt, _rt, role, t in COLUMNS}
    out = [f"<column datatype='{c[n][0]}' name='[{n}]' role='{c[n][1]}' type='{c[n][2]}' />"
           for n in ("chart", "item", "sort_order", "unit", "value")]
    out += [
        "<column-instance column='[chart]' derivation='None' name='[none:chart:nk]' pivot='key' type='nominal' />",
        "<column-instance column='[item]' derivation='None' name='[none:item:nk]' pivot='key' type='nominal' />",
        "<column-instance column='[sort_order]' derivation='Sum' name='[sum:sort_order:qk]' pivot='key' type='quantitative' />",
        "<column-instance column='[unit]' derivation='None' name='[none:unit:nk]' pivot='key' type='nominal' />",
        "<column-instance column='[value]' derivation='Sum' name='[sum:value:qk]' pivot='key' type='quantitative' />",
    ]
    return "\n            ".join(out)


def worksheet_xml(name: str, chart: str, mark: str, orient: str, color: str) -> str:
    item, value, unit = f("item"), f("value", "sum", "qk"), f("unit")
    if orient == "text":
        rows, cols = f"({item} / {unit})", ""
    elif orient == "horizontal":
        rows, cols = item, value
    else:
        rows, cols = value, item
    member = escape(f'"{chart}"', {'"': "&quot;"})
    return f"""
    <worksheet name={quoteattr(name)}>
      <table>
        <view>
          <datasources>
            <datasource caption='dashboard_data' name='{DS}' />
          </datasources>
          <datasource-dependencies datasource='{DS}'>
            {deps()}
          </datasource-dependencies>
          <filter class='categorical' column='{f("chart")}'>
            <groupfilter function='member' level='[none:chart:nk]' member='{member}' user:ui-domain='database' user:ui-enumeration='inclusive' user:ui-marker='enumerate' />
          </filter>
          <sort class='computed' column='{item}' direction='ASC' using='{f("sort_order", "sum", "qk")}' />
          <slices>
            <column>{f("chart")}</column>
          </slices>
          <aggregation value='true' />
        </view>
        <style />
        <panes>
          <pane selection-relaxation-option='selection-relaxation-allow'>
            <view>
              <breakdown value='auto' />
            </view>
            <mark class='{mark}' />
            <encodings>
              <text column='{value}' />
            </encodings>
            <style>
              <style-rule element='mark'>
                <format attr='mark-labels-show' value='true' />
                <format attr='mark-color' value='{color}' />
              </style-rule>
            </style>
          </pane>
        </panes>
        <rows>{rows}</rows>
        <cols>{cols}</cols>
      </table>
      <simple-id uuid='{{{str(uuid.uuid5(uuid.NAMESPACE_DNS, name)).upper()}}}' />
    </worksheet>"""


def dashboard_xml() -> str:
    W = H = 100000
    zid = iter(range(3, 100))
    z = []

    def text(y, h, runs):
        return (f"<zone h='{h}' id='{next(zid)}' type-v2='text' w='{W}' x='0' y='{y}'>"
                f"<formatted-text>{runs}</formatted-text></zone>")

    z.append(text(0, 7000,
        "<run bold='true' fontsize='18'>Fellwerk: demand is growing, our capacity leaks away</run>"
        "<run>&#10;</run><run fontsize='10'>10 salons, Dec 2025 to Nov 2026. Coral = the problem, teal = what fixes it. "
        "AI operations layer: M1 fill every slot (charts 1-2), M2 24/7 booking assistant (4-5), M3 smart staffing (3).</run>"))
    z.append(f"<zone h='17000' id='{next(zid)}' name={quoteattr(SHEETS[0][0])} w='{W}' x='0' y='7000' />")
    row_y, row_h = [24000, 59000], 35000
    grid = [SHEETS[1:4], SHEETS[4:7]]
    for r, sheets in enumerate(grid):
        x = 0
        for s in sheets:
            z.append(f"<zone h='{row_h}' id='{next(zid)}' name={quoteattr(s[0])} w='33333' x='{x}' y='{row_y[r]}' />")
            x += 33333
    z.append(text(94000, 6000,
        "<run fontsize='9'>Data: messages, appointments and revenue are SYNTHETIC (no real customer data). "
        "Berlin dog numbers are REAL (Berliner Finanzverwaltung via Berliner Kurier / Bund der Steuerzahler). "
        "Market context: ZZF/IVH 2025, gehalt.de, SimplyBook.me, Zenoti. Full list: research/sector_research.md</run>"))
    return f"""
    <dashboard name='Fellwerk for Chleo'>
      <style />
      <size maxheight='1000' maxwidth='1500' minheight='1000' minwidth='1500' sizing-mode='fixed' />
      <zones>
        <zone h='{H}' id='1' type-v2='layout-basic' w='{W}' x='0' y='0'>
          {''.join(z)}
        </zone>
      </zones>
      <simple-id uuid='{{{str(uuid.uuid5(uuid.NAMESPACE_DNS, "dashboard")).upper()}}}' />
    </dashboard>"""


CARDS = """
      <cards>
        <edge name='left'>
          <strip size='160'>
            <card type='pages' />
            <card type='filters' />
            <card type='marks' />
          </strip>
        </edge>
        <edge name='top'>
          <strip size='2147483647'>
            <card type='columns' />
          </strip>
          <strip size='2147483647'>
            <card type='rows' />
          </strip>
        </edge>
      </cards>"""


def windows_xml() -> str:
    def sid(key: str) -> str:
        return f"<simple-id uuid='{{{str(uuid.uuid5(uuid.NAMESPACE_DNS, 'win-' + key)).upper()}}}' />"
    out = []
    for s in SHEETS:
        out.append(f"""
    <window class='worksheet' name={quoteattr(s[0])}>{CARDS}
      <viewpoint>
        <zoom type='entire-view' />
      </viewpoint>
      {sid(s[0])}
    </window>""")
    vps = "".join(f"""
        <viewpoint name={quoteattr(s[0])}>
          <zoom type='entire-view' />
        </viewpoint>""" for s in SHEETS)
    out.append(f"""
    <window class='dashboard' maximized='true' name='Fellwerk for Chleo'>
      <viewpoints>{vps}
      </viewpoints>
      <active id='-1' />
      {sid('dashboard')}
    </window>""")
    return "".join(out)


def workbook_xml() -> str:
    sheets = "".join(worksheet_xml(*s) for s in SHEETS)
    return f"""<?xml version='1.0' encoding='utf-8' ?>
<workbook original-version='18.1' source-build='2024.2.1 (20242.24.0711.1636)' source-platform='mac' version='18.1' xmlns:user='http://www.tableausoftware.com/xml/user'>
  <document-format-change-manifest>
    <_.fcp.ObjectModelEncapsulateLegacy.true...ObjectModelEncapsulateLegacy />
    <_.fcp.ObjectModelExtractV2.true...ObjectModelExtractV2 />
    <_.fcp.ObjectModelTableType.true...ObjectModelTableType />
    <_.fcp.SchemaViewerObjectModel.true...SchemaViewerObjectModel />
    <SheetIdentifierTracking />
    <_.fcp.VConnDownstreamExtractsWithWarnings.true...VConnDownstreamExtractsWithWarnings />
    <WindowsPersistSimpleIdentifiers />
  </document-format-change-manifest>
  <preferences>
    <preference name='ui.encoding.shelf.height' value='24' />
    <preference name='ui.shelf.height' value='26' />
  </preferences>
  <datasources>{datasource_xml()}
  </datasources>
  <worksheets>{sheets}
  </worksheets>
  <dashboards>{dashboard_xml()}
  </dashboards>
  <windows source-height='30'>{windows_xml()}
  </windows>
</workbook>
"""


def main() -> None:
    xml = workbook_xml()
    twb = ROOT / "dashboard" / "dashboard.twb"
    twb.write_text(xml, encoding="utf-8")
    hyper = ROOT / "dashboard" / "dashboard_data.hyper"
    build_hyper(hyper)
    with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("dashboard.twb", xml)
        z.write(DATA, "Data/dashboard/dashboard_data.csv")
        z.write(hyper, HYPER_NAME)
    hyper.unlink()
    print("wrote", OUT, "and", twb)


if __name__ == "__main__":
    main()
