// Saving a file the engine made: the Android app's own picker when present, else a download.
export function saveFile(name, bytes, type = "application/octet-stream") {
  if (window.TaxoraAndroid) {
    window.TaxoraAndroid.saveFile(name, type, base64(bytes));
    return;
  }
  const url = URL.createObjectURL(new Blob([bytes], { type }));
  const link = document.createElement("a");
  link.href = url;
  link.download = name;
  document.body.append(link);
  link.click();
  link.remove();
  setTimeout(() => URL.revokeObjectURL(url), 60000);
}

export function base64(bytes) {
  let text = "";
  for (let i = 0; i < bytes.length; i += 0x8000) text += String.fromCharCode.apply(null, bytes.subarray(i, i + 0x8000));
  return btoa(text);
}

export function printFile(name, bytes) {
  window.TaxoraAndroid.printPdf(name, base64(bytes));
}
