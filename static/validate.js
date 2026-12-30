// Client-side rules. The server repeats them; never rely on this file alone.
function validateItem(rawName, rawQuantity) {
  const name = rawName.trim();
  if (!name) return {error: 'Enter an item name.'};
  const digits = rawQuantity.trim();
  const quantity = Number(digits);
  if (!/^[0-9]+$/.test(digits) || !Number.isSafeInteger(quantity) || quantity < 1) {
    return {error: 'Quantity must be a positive whole number.'};
  }
  return {item: {name, quantity}};
}
if (typeof module !== 'undefined') module.exports = {validateItem};
