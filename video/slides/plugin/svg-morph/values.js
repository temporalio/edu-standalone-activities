// Reading the values that blend: numbers, colors, number patterns and
// transforms.

export function parseNumber(value) {
  if (value === null || value.trim() === "" || isNaN(Number(value))) return null;
  return Number(value);
}

// A color as [red, green, blue, alpha], or null for anything else ("none",
// references, names).
export function parseColor(value) {
  if (!value) return null;

  const hex = value.trim().match(/^#([0-9a-f]{3}|[0-9a-f]{6})$/i);
  if (hex) {
    const digits = hex[1].length === 3 ? [...hex[1]].map(digit => digit + digit).join("") : hex[1];
    return [0, 2, 4].map(start => parseInt(digits.slice(start, start + 2), 16)).concat(1);
  }

  const rgb = value.trim().match(/^rgba?\(([^)]+)\)$/i);
  if (rgb) {
    const parts = rgb[1].split(",").map(part => Number(part.trim()));
    return [parts[0], parts[1], parts[2], parts.length > 3 ? parts[3] : 1];
  }

  return null;
}

// A value split into its numbers and the text around them, so two values
// with the same arrangement can be blended number by number. Only plain
// numbers, number lists and path data count; anything with other words in it
// (a reference, a filter step's name) is null, so it never blends.
export function splitNumbers(value) {
  if (value === null || value.includes("url(")) return null;

  const numbers = [];
  const skeleton = value.replace(/-?\d*\.?\d+(?:e[-+]?\d+)?/gi, match => {
    numbers.push(Number(match));
    return "#";
  });
  if (numbers.length === 0 || !/^[#\s,MLHVCSQTAZ]*$/i.test(skeleton)) return null;

  return { skeleton, numbers };
}

// The element's transform as one matrix [a, b, c, d, e, f]: each of its
// transforms in turn, multiplied together. The element is left as it is.
export function matrixOf(element) {
  const list = element.transform && element.transform.baseVal;
  if (!list) return [1, 0, 0, 1, 0, 0];

  let matrix = new DOMMatrix();
  for (let i = 0; i < list.numberOfItems; i++) {
    matrix = matrix.multiply(list.getItem(i).matrix);
  }
  return [matrix.a, matrix.b, matrix.c, matrix.d, matrix.e, matrix.f];
}

// A matrix split into the motions people think in: move, turn, stretch and
// slant. Blending these separately keeps a rotating shape its own size the
// whole way round; blending the raw matrix numbers would shrink it mid-turn.
export function decompose([a, b, c, d, e, f]) {
  const scaleX = Math.hypot(a, b);
  const rotation = Math.atan2(b, a);
  const skew = Math.atan2(a * c + b * d, scaleX * scaleX);
  const scaleY = (a * d - b * c) / scaleX;
  return { translateX: e, translateY: f, rotation, skew, scaleX, scaleY };
}

export function compose({ translateX, translateY, rotation, skew, scaleX, scaleY }) {
  const cos = Math.cos(rotation);
  const sin = Math.sin(rotation);
  const tan = Math.tan(skew);
  return [
    scaleX * cos, scaleX * sin,
    scaleY * (cos * tan - sin), scaleY * (sin * tan + cos),
    translateX, translateY,
  ];
}

// The angle to turn through from one rotation to another, the short way round.
export function shortestTurn(from, to) {
  let turn = (to - from) % (2 * Math.PI);
  if (turn > Math.PI) turn -= 2 * Math.PI;
  if (turn < -Math.PI) turn += 2 * Math.PI;
  return turn;
}

// The definition an element refers to through an attribute such as filter or
// mask, looked up in the element's own SVG.
export function referenceOf(element, attribute) {
  const reference = (element.getAttribute(attribute) || "").match(/^url\(#(.+)\)$/);
  return reference ? element.ownerSVGElement.querySelector(`#${CSS.escape(reference[1])}`) : null;
}
