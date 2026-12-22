import fs from "node:fs/promises";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { pathToFileURL } from "node:url";
const { Workbook, SpreadsheetFile } = await import(process.env.ARTIFACT_TOOL_MODULE
  ? pathToFileURL(process.env.ARTIFACT_TOOL_MODULE).href : "@oai/artifact-tool");

const root = path.dirname(fileURLToPath(import.meta.url));
const data = JSON.parse(await fs.readFile(path.join(root,"register_data.json"),"utf8"));
const out = path.join(root,"..","governance");
await fs.mkdir(out,{recursive:true});
const names = {inventory:"data_dictionary",glossary:"business_glossary",
  cde_register:"cde_register",raci:"raci_matrix",lineage:"data_lineage",
  performance_benchmark:"performance_benchmark",data_ownership:"data_ownership"};
function column(n) {
  let s="";
  for (n++;n;n=Math.floor((n-1)/26)) s=String.fromCharCode(65+(n-1)%26)+s;
  return s;
}
for (const [key,filename] of Object.entries(names)) {
  const wb=Workbook.create();
  const sheet=wb.worksheets.add("Register");
  const {headers,rows}=data[key];
  const end=column(headers.length-1);
  sheet.getRange(`A1:${end}${rows.length+1}`).values=[headers,...rows];
  if (key==="performance_benchmark") {
    sheet.getRange("B7").formulas=[["=(B3-B4)*B5"]];
    sheet.getRange("B8").formulas=[["=B7*B6"]];
  }
  sheet.getRange(`A1:${end}1`).format={
    fill:"#17324D",font:{bold:true,color:"#FFFFFF"},rowHeight:26
  };
  for (let i=0;i<headers.length;i++) {
    const width=Math.min(64,Math.max(14,headers[i].length+3,
      ...rows.map(r=>String(r[i]??"").length+2)));
    sheet.getRange(`${column(i)}:${column(i)}`).format.columnWidth=width;
  }
  wb.recalculate();
  const file=await SpreadsheetFile.exportXlsx(wb);
  const destination=key==="performance_benchmark" ? path.join(root,"..","reports") : out;
  await fs.mkdir(destination,{recursive:true});
  await file.save(path.join(destination,filename+".xlsx"));
  if (process.env.RENDER_QA) {
    const qa=path.join(root,"qa");
    await fs.mkdir(qa,{recursive:true});
    const image=await wb.render({sheetName:"Register",range:`A1:${end}${Math.min(rows.length+1,12)}`,scale:1});
    await fs.writeFile(path.join(qa,filename+".png"),new Uint8Array(await image.arrayBuffer()));
  }
}
