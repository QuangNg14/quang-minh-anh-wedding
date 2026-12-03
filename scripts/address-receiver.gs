// Deploy from a private Google Sheet; set SHEET_ID in Script Properties.
function doPost(event) {
  const name = (event.parameter.name || '').trim();
  const address = (event.parameter.address || '').replace(/\r\n/g, '\n').trim();
  const contact = (event.parameter.contact || '').replace(/\r\n/g, '\n').trim();
  if (!name || !address || name.length > 200 || address.length > 1500 || contact.length > 500) return acknowledgement(false);

  const id = PropertiesService.getScriptProperties().getProperty('SHEET_ID');
  const sheet = SpreadsheetApp.openById(id).getSheetByName('Invitations');
  // Prefix guest text with an apostrophe so Sheets never evaluates it as a formula.
  sheet.appendRow([new Date(), "'" + name, "'" + address, contact ? "'" + contact : '']);
  return acknowledgement(true);
}

function acknowledgement(ok) {
  return ContentService.createTextOutput(JSON.stringify({ ok: ok }))
    .setMimeType(ContentService.MimeType.JSON);
}
