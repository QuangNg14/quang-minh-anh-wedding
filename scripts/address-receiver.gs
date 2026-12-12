// Paste in Extensions > Apps Script inside a private Google Sheet (zero config needed).
// Optional: set SHEET_ID in Script Properties only if deployed as a standalone script.
function doPost(event) {
  const name = (event.parameter.name || '').trim();
  const address = (event.parameter.address || '').replace(/\r\n/g, '\n').trim();
  const contact = (event.parameter.contact || '').replace(/\r\n/g, '\n').trim();
  if (!name || !address || name.length > 200 || address.length > 1500 || contact.length > 500) {
    return acknowledgement(false);
  }

  const lock = LockService.getScriptLock();
  lock.waitLock(10000);
  try {
    const id = PropertiesService.getScriptProperties().getProperty('SHEET_ID');
    const book = id ? SpreadsheetApp.openById(id) : SpreadsheetApp.getActiveSpreadsheet();
    const sheet = book.getSheetByName('Invitations') || book.getSheets()[0];
    if (sheet.getLastRow() === 0) {
      sheet.appendRow(['Received', 'Name(s)', 'Mailing Address', 'Preferred Contact']);
    }
    // Prefix guest text with an apostrophe so Sheets never evaluates it as a formula.
    sheet.appendRow([new Date(), "'" + name, "'" + address, contact ? "'" + contact : '']);
  } finally {
    lock.releaseLock();
  }
  return acknowledgement(true);
}

function acknowledgement(ok) {
  return ContentService.createTextOutput(JSON.stringify({ ok: ok }))
    .setMimeType(ContentService.MimeType.JSON);
}
