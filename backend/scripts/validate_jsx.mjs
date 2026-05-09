import { parseExpression } from "@babel/parser";

const ALLOWED_COMPONENTS = new Set([
  "ResponsiveContainer",
  "BarChart",
  "Bar",
  "LineChart",
  "Line",
  "PieChart",
  "Pie",
  "Cell",
  "AreaChart",
  "Area",
  "CartesianGrid",
  "XAxis",
  "YAxis",
  "Tooltip",
  "Legend"
]);

const RAW_BLOCKLIST = [
  /\bimport\b/i,
  /\bexport\b/i,
  /\bfunction\b/i,
  /=>/,
  /fetch\s*\(/i,
  /\baxios\b/i,
  /<\s*script/i,
  /<\s*iframe/i,
  /\beval\s*\(/i,
  /\bFunction\s*\(/i,
  /dangerouslySetInnerHTML/i
];

const source = await readStdin();
const errors = [];
const components = new Set();

for (const pattern of RAW_BLOCKLIST) {
  if (pattern.test(source)) {
    errors.push(`Blocked pattern detected: ${pattern}`);
  }
}

try {
  const ast = parseExpression(source, {
    plugins: ["jsx"],
    sourceType: "module"
  });

  if (ast.type !== "JSXElement") {
    errors.push("Generated output must be a single JSX element.");
  } else {
    walkElement(ast, errors, components);
  }
} catch (error) {
  errors.push(`JSX syntax error: ${error.message}`);
}

process.stdout.write(
  JSON.stringify({
    valid: errors.length === 0,
    errors,
    components: Array.from(components)
  })
);

function walkElement(node, issues, seenComponents) {
  const tagName = getTagName(node.openingElement.name);
  if (!tagName) {
    issues.push("Every JSX element must use a simple component name.");
  } else {
    seenComponents.add(tagName);
    if (!ALLOWED_COMPONENTS.has(tagName)) {
      issues.push(`Component ${tagName} is not allowed.`);
    }
  }

  for (const attribute of node.openingElement.attributes) {
    if (attribute.type !== "JSXAttribute") {
      issues.push("Spread attributes are not allowed.");
      continue;
    }

    const attributeName = getAttributeName(attribute.name);
    if (attributeName && /^on/i.test(attributeName)) {
      issues.push(`Event handler ${attributeName} is not allowed.`);
    }
    if (attributeName === "dangerouslySetInnerHTML") {
      issues.push("dangerouslySetInnerHTML is not allowed.");
    }

    if (!attribute.value) {
      continue;
    }

    if (attribute.value.type === "StringLiteral") {
      continue;
    }

    if (attribute.value.type === "JSXExpressionContainer") {
      if (!isSafeExpression(attribute.value.expression)) {
        issues.push(`Attribute ${attributeName} contains an unsafe expression.`);
      }
      continue;
    }

    issues.push(`Attribute ${attributeName} uses an unsupported value type.`);
  }

  for (const child of node.children) {
    if (child.type === "JSXText") {
      if (child.value.trim() !== "") {
        issues.push("Literal text children are not allowed.");
      }
      continue;
    }

    if (child.type === "JSXElement") {
      walkElement(child, issues, seenComponents);
      continue;
    }

    if (child.type === "JSXExpressionContainer") {
      if (child.expression.type !== "JSXEmptyExpression") {
        issues.push("Expression children are not allowed.");
      }
      continue;
    }

    issues.push(`Unsupported child node type: ${child.type}.`);
  }
}

function isSafeExpression(node) {
  if (!node) {
    return false;
  }

  switch (node.type) {
    case "Identifier":
      return node.name === "data";
    case "StringLiteral":
    case "NumericLiteral":
    case "BooleanLiteral":
    case "NullLiteral":
      return true;
    case "ObjectExpression":
      return node.properties.every((property) => {
        if (property.type !== "ObjectProperty" || property.computed) {
          return false;
        }
        if (
          property.key.type !== "Identifier" &&
          property.key.type !== "StringLiteral"
        ) {
          return false;
        }
        return isSafeExpression(property.value);
      });
    case "ArrayExpression":
      return node.elements.every((element) => element && isSafeExpression(element));
    case "UnaryExpression":
      return ["-", "+"].includes(node.operator) && isSafeExpression(node.argument);
    default:
      return false;
  }
}

function getTagName(nameNode) {
  if (!nameNode) {
    return null;
  }
  if (nameNode.type === "JSXIdentifier") {
    return nameNode.name;
  }
  return null;
}

function getAttributeName(nameNode) {
  if (!nameNode) {
    return null;
  }
  if (nameNode.type === "JSXIdentifier") {
    return nameNode.name;
  }
  return null;
}

function readStdin() {
  return new Promise((resolve, reject) => {
    let buffer = "";
    process.stdin.setEncoding("utf8");
    process.stdin.on("data", (chunk) => {
      buffer += chunk;
    });
    process.stdin.on("end", () => resolve(buffer.trim()));
    process.stdin.on("error", reject);
  });
}

