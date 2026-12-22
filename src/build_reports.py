"""Generate governance policy, workflow and executive PDFs."""
from pathlib import Path
from xml.sax.saxutils import escape
from .pipeline import ROOT
from .export_registers import export
import json

def build():
    from reportlab.lib import colors
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.lib.pagesizes import A4
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
    export()
    m=json.loads((ROOT/"artifacts/register_data.json").read_text(encoding="utf-8"))["summary"]
    navy=colors.HexColor("#17324D"); teal=colors.HexColor("#087F8C")
    styles=getSampleStyleSheet()
    styles.add(ParagraphStyle(name="FBTitle",fontName="Helvetica-Bold",fontSize=24,leading=29,textColor=navy,spaceAfter=12))
    styles.add(ParagraphStyle(name="FBHead",fontName="Helvetica-Bold",fontSize=13,leading=17,textColor=teal,spaceBefore=12,spaceAfter=5))
    styles.add(ParagraphStyle(name="FBBody",fontName="Helvetica",fontSize=10.5,leading=15,textColor=navy,spaceAfter=7))
    styles.add(ParagraphStyle(name="FBCell",fontName="Helvetica",fontSize=9,leading=12,textColor=navy))
    def page(canvas,doc):
        w,h=A4
        canvas.setFillColor(navy); canvas.rect(0,h-12*mm,w,12*mm,fill=1,stroke=0)
        canvas.setFillColor(colors.white); canvas.setFont("Helvetica-Bold",9)
        canvas.drawString(18*mm,h-8*mm,"FINBRIDGE SECURITIES  /  GOVERNANCE")
        canvas.setFillColor(teal); canvas.setFont("Helvetica",8)
        canvas.drawString(18*mm,10*mm,"Synthetic training scenario  |  01 Dec 2026")
        canvas.drawRightString(w-18*mm,10*mm,str(doc.page))
    def make(filename,title,sections):
        p=ROOT/filename; p.parent.mkdir(parents=True,exist_ok=True)
        doc=SimpleDocTemplate(str(p),pagesize=A4,leftMargin=18*mm,rightMargin=18*mm,topMargin=20*mm,bottomMargin=18*mm)
        story=[Paragraph(escape(title),styles["FBTitle"])]
        for heading,body in sections:
            story.append(Paragraph(escape(heading),styles["FBHead"]))
            if isinstance(body,list):
                cells=[[Paragraph(escape(str(v)),styles["FBCell"]) for v in row] for row in body]
                table=Table(cells,colWidths=[174*mm/len(cells[0])]*len(cells[0]),repeatRows=1,hAlign="LEFT")
                table.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,0),colors.HexColor("#D7E9ED")),
                    ("ROWBACKGROUNDS",(0,1),(-1,-1),[colors.white,colors.HexColor("#F2F6F8")]),
                    ("VALIGN",(0,0),(-1,-1),"TOP"),("BOTTOMPADDING",(0,0),(-1,-1),6),
                    ("TOPPADDING",(0,0),(-1,-1),6)]))
                story.append(table)
            else:
                story.append(Paragraph(escape(body),styles["FBBody"]))
        doc.build(story,onFirstPage=page,onLaterPages=page)
    make("governance/data_quality_policy.pdf","Data quality policy",[
      ("Scope","Applies to the five FinBridge synthetic datasets. Domain owners approve definitions and thresholds; stewards investigate exceptions; custodians implement corrections."),
      ("Control dimensions",[["Dimension","Control intent"],["Completeness","Required values are present"],["Uniqueness","Business keys do not repeat"],["Validity","Values meet approved formats and ranges"],["Consistency","Related fields agree"],["Accuracy","References agree with trusted records"],["Timeliness","Source updates meet the simulated monthly SLA"]]),
      ("Measurement","Quality is passed applicable row checks divided by total applicable row checks. All 45 rules apply to every row in their dataset. Nulls are checked by explicit completeness rules. Thresholds are proposed internal policy."),
      ("Response","Create a ticket for each failed row and rule. Assign the domain steward, investigate, correct, revalidate and obtain approval before closure.")])
    make("governance/data_lineage.pdf","Data lineage",[
      ("Processing path","Source systems feed five staging tables. SQL rules validate staging rows. Canonical views trim codes, cast integers and round amounts. Governance views aggregate quality and issues for reporting."),
      ("Source-to-target examples",[["Source","Transformation","Target"],["trades.transaction_amount","Round numeric to 2 decimals","canonical_trades.transaction_amount"],["clients.client_id","Trim and uppercase","canonical_clients.client_id"],["settlements.settlement_amount","Round numeric to 2 decimals","canonical_settlements.settlement_amount"],["accounts.base_currency","Trim and uppercase","canonical_accounts.base_currency"]]),
      ("Coverage","The data_lineage workbook maps every attribute to its source, transformation and canonical view. The financial_overview view computes trade amounts and joins the first matching settlement by ingestion row.")])
    make("workflows/issue_remediation.pdf","Issue remediation",[
      ("Lifecycle",[["Stage","Action"],["Open","Rule creates a ticket with owner and deadline"],["Investigating","Steward records the investigation"],["Corrected","Custodian or business team updates the source row"],["Revalidated","The original rule passes on the corrected row"],["Closed","Steward records approval"]]),
      ("Audit","Each transition records a timestamp and explanation. If revalidation fails, return to investigation. A closed ticket covers one row and one rule; other failures remain open.")])
    make("workflows/cde_approval.pdf","CDE approval",[
      ("Assess","Score regulatory, financial, operational and reporting impact from 1 to 5. Apply weights of 30%, 30%, 25% and 15%. Scores of at least 4 are critical."),
      ("Approve","The domain owner reviews the assessment with the steward. Assign an owner, steward and quality threshold. Record the approved entry in the CDE register."),
      ("Review","Reassess when a source, definition or regulatory dependency changes. Governance Office coordinates the review.")])
    make("workflows/escalation_process.pdf","Escalation process",[
      ("Resolution targets",[["Severity","Target"],["Critical","4 elapsed hours"],["High","24 elapsed hours"],["Medium","3 weekdays"],["Low","5 weekdays"]]),
      ("Escalate","Review open tickets against due_at. The steward informs the domain owner when a deadline is exceeded. Critical issues are raised immediately to the owner."),
      ("Calendar","Weekdays mean Monday to Friday. Public holidays are excluded from this demonstration calendar. SLA compliance uses closed tickets only.")])
    make("reports/executive_summary.pdf","Executive governance summary",[
      ("Scope",f"The demonstration monitors {m['records']:,} synthetic records across five datasets. The inventory covers {m['attributes']} attributes and {m['terms']} glossary terms. {m['cdes']} CDEs have assigned owners."),
      ("Measured results",[["Metric","Result"],["Current weighted check pass rate",f"{m['quality']:.2%}"],["Tickets created",f"{m['issues']:,}"],["Simulated closed tickets",f"{m['closed']:,}"],["SLA compliance on closed tickets",f"{m['sla']:.1%}"]]),
      ("Interpretation","A record can fail multiple checks. The current snapshot follows 600 simulated repairs. SLA timestamps are simulated and cover closed tickets only. Open tickets require investigation."),
      ("Productivity scenario","At 4 manual hours versus 0.25 hours per day over 250 days, the estimated capacity released is 937.5 hours. At EUR 35 per hour this equals EUR 32,812.50 in potential productivity value. This is a scenario, not realised savings."),
      ("Recommendation","Prioritise open critical issues, review repeated causes with domain owners and monitor quality by dimension after each remediation cycle.")])

if __name__=="__main__":
    build()
