// ---------------------------------------------------------------------------
// Frontera estate workforce.
//
// Each citizen:
//   name         display name
//   people       key in PEOPLES
//   role         short role label
//   age          years
//   arrives      "start" | "conditional"
//   temperament  the five axes from needs.mjs, each 0..1
//   skills       skill id -> level 0..SKILL_MAX
//   line         one-sentence greeting in their voice
//   essential    story character: knocked down, never killed (CrimeSystem)
// ---------------------------------------------------------------------------

export const PEOPLES = {
  human: { model: 'citizen_human', speed: 1.4 },
};

export const CITIZENS = {
  steward: {
    name: "Estate Steward",
    people: "human",
    role: "Estate Steward",
    age: 42,
    arrives: "start",
    temperament: {"diligence": 0.7, "boldness": 0.85, "warmth": 0.65, "curiosity": 0.5, "pride": 0.9},
    skills: {"teaching": 5, "hauling": 3},
    line: "The baron needs an account of the stores before dusk.",
    essential: true,
    post: [4, 6], uniform: "#344463",
  },
  excavator: {
    name: "Excavator",
    people: "human",
    role: "Excavator",
    age: 41,
    arrives: "start",
    temperament: {"diligence": 0.9, "boldness": 0.6, "warmth": 0.55, "curiosity": 0.9, "pride": 0.4},
    skills: {"digging": 9, "engineering": 6, "masonry": 4},
    line: "Show me where the water should go and I'll dig it there.",
  },
  porter: {
    name: "Porter",
    people: "human",
    role: "Porter",
    age: 34,
    arrives: "start",
    temperament: {"diligence": 0.8, "boldness": 0.5, "warmth": 0.5, "curiosity": 0.4, "pride": 0.5},
    skills: {"hauling": 9, "felling": 4, "digging": 4},
    line: "Where do you want the clay delivered, Master Lloyd?",
    essential: true,
    post: [-6, 4], uniform: "#786451",
  },
  farmer: {
    name: "Tenant Farmer",
    people: "human",
    role: "Tenant Farmer",
    age: 24,
    arrives: "start",
    temperament: {"diligence": 0.8, "boldness": 0.45, "warmth": 0.7, "curiosity": 0.5, "pride": 0.4},
    skills: {"farming": 8, "hauling": 4},
    line: "If we can irrigate this field, we can feed another crew.",
    essential: true,
    post: [0, 8], uniform: "#4b7155",
  },
  apprentice: {
    name: "Apprentice",
    people: "human",
    role: "Apprentice",
    age: 19,
    arrives: "start",
    temperament: {"diligence": 0.25, "boldness": 0.6, "warmth": 0.6, "curiosity": 0.85, "pride": 0.35},
    skills: {"hauling": 1, "crafting": 2},
    line: "I'm keeping watch. Nobody told me to. I just am.",
  },
  mason: {
    name: "Master Mason",
    people: "human",
    role: "Master Mason",
    age: 36,
    arrives: "start",
    temperament: {"diligence": 0.75, "boldness": 0.55, "warmth": 0.5, "curiosity": 0.6, "pride": 0.5},
    skills: {"carpentry": 8, "crafting": 6, "masonry": 6},
    line: "I’ll check the flues before we set the floor.",
    essential: true,
    post: [10, 2], uniform: "#537387",
  },
  sawyer: {
    name: "Sawyer",
    people: "human",
    role: "Sawyer",
    age: 67,
    arrives: "start",
    temperament: {"diligence": 0.7, "boldness": 0.4, "warmth": 0.5, "curiosity": 0.45, "pride": 0.6},
    skills: {"felling": 9, "hauling": 4},
    line: "I can cut the joists once you give me the span.",
    essential: true,
    post: [-12, -6], uniform: "#795342",
  },
  clerk: {
    name: "Estate Clerk",
    people: "human",
    role: "Estate Clerk",
    age: 27,
    arrives: "start",
    temperament: {"diligence": 0.6, "boldness": 0.35, "warmth": 0.45, "curiosity": 0.9, "pride": 0.35},
    skills: {"scholarship": 7, "teaching": 3},
    line: "If nobody writes it down, we'll forget how we survived.",
  },
  physician: {
    name: "Baron’s Physician",
    people: "human",
    role: "Baron’s Physician",
    age: 71,
    arrives: "start",
    temperament: {"diligence": 0.7, "boldness": 0.5, "warmth": 0.95, "curiosity": 0.6, "pride": 0.5},
    skills: {"healing": 10, "teaching": 4},
    line: "Sit. Drink this. Don't argue with an old woman.",
  },
  guard: {
    name: "Estate Guard",
    people: "human",
    role: "Estate Guard",
    age: 30,
    arrives: "start",
    temperament: {"diligence": 0.65, "boldness": 0.9, "warmth": 0.55, "curiosity": 0.4, "pride": 0.6},
    skills: {"combat": 8, "hauling": 3},
    line: "I'll take first watch. And second, if I have to.",
  },
  cook: {
    name: "Manor Cook",
    people: "human",
    role: "Manor Cook",
    age: 45,
    arrives: "start",
    temperament: {"diligence": 0.85, "boldness": 0.4, "warmth": 0.8, "curiosity": 0.5, "pride": 0.45},
    skills: {"cooking": 9, "farming": 3},
    line: "Bring me anything that grew or ran, and I'll make it a meal.",
  },
};
