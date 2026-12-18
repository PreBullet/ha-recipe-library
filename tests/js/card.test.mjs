// Tests of the photo signing in the card (run with: node --test tests/js/*.test.mjs).
//
// The card is one browser file without a build step, so it is loaded the way
// a browser would run it, in a sandbox with just enough stubs. Only the logic
// without a DOM is tested here: the signer and the loading of a photo into an
// <img> (a plain object stands in for the element).

import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import vm from "node:vm";

const SOURCE = readFileSync(
  new URL(
    "../../custom_components/recipe_library/frontend/recipe-library-card.js",
    import.meta.url,
  ),
  "utf8",
);

const context = vm.createContext({
  HTMLElement: class {},
  Node: class {},
  customElements: { get: () => undefined, define() {} },
  window: {},
  document: {},
  CSS: {},
  setTimeout,
});
vm.runInContext(SOURCE, context);
const { PhotoSigner, signerFor, showPhoto, IMAGE_URL, SIGN_CHUNK } = vm.runInContext(
  "({ PhotoSigner, signerFor, showPhoto, IMAGE_URL, SIGN_CHUNK })",
  context,
);

const NAME_A = `${"a".repeat(32)}.jpg`;
const NAME_B = `${"b".repeat(32)}.png`;
const NAME_C = `${"c".repeat(32)}.webp`;
const HOUR = 3600;

/** Wait until everything that can run has run (also the short wait before a renewal). */
const settle = () => new Promise((resolve) => setTimeout(resolve, 25));

/** Wait a number of milliseconds. */
const wait = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

/** A fake server: answers like the integration and records the messages. */
function makeServer({ seconds = HOUR, renewWindow = 2 } = {}) {
  const server = {
    calls: [],
    serial: 0,
    fail: false,
    clock: 0,
    answer(names, serial) {
      return {
        images: Object.fromEntries(names.map((n) => [n, `${IMAGE_URL}${n}?authSig=s${serial}`])),
        expires_in: seconds,
      };
    },
    async send(message) {
      // A copy made here: what comes from the sandbox has other prototypes.
      server.calls.push(JSON.parse(JSON.stringify(message)));
      server.serial += 1;
      const serial = server.serial;
      if (server.gate) await server.gate; // a test can hold the answer back
      if (server.fail) throw new Error("no connection");
      return server.override ? server.override(message) : server.answer(message.images, serial);
    },
  };
  server.signer = new PhotoSigner((m) => server.send(m), () => server.clock, renewWindow);
  return server;
}

const path = (name, serial) => `${IMAGE_URL}${name}?authSig=s${serial}`;

test("one photo is signed with one call", async () => {
  const server = makeServer();
  assert.equal(await server.signer.path(NAME_A), path(NAME_A, 1));
  assert.deepEqual(server.calls, [{ type: "recipe_library/image/sign", images: [NAME_A] }]);
});

test("photos asked for at the same moment are signed together", async () => {
  const server = makeServer();
  const [a, b, c] = await Promise.all([
    server.signer.path(NAME_A),
    server.signer.path(NAME_B),
    server.signer.path(NAME_C),
  ]);
  assert.equal(server.calls.length, 1);
  assert.deepEqual(server.calls[0].images, [NAME_A, NAME_B, NAME_C]);
  assert.deepEqual([a, b, c], [path(NAME_A, 1), path(NAME_B, 1), path(NAME_C, 1)]);
});

test("a photo that is asked for twice is signed once", async () => {
  const server = makeServer();
  const [first, second] = await Promise.all([server.signer.path(NAME_A), server.signer.path(NAME_A)]);
  assert.equal(first, second);
  assert.deepEqual(server.calls[0].images, [NAME_A]);
});

test("a photo that is asked for while its address is on the way shares the call", async () => {
  const server = makeServer();
  const first = server.signer.path(NAME_A);
  await settle(); // the call has been sent, the answer is not processed yet? either way: one call
  const second = server.signer.path(NAME_A);
  assert.equal(await first, await second);
  assert.equal(server.calls.length, 1);
});

test("an address is reused and not signed again", async () => {
  const server = makeServer();
  await server.signer.path(NAME_A);
  assert.equal(await server.signer.path(NAME_A), path(NAME_A, 1));
  assert.equal(server.calls.length, 1);
});

test("an address is renewed shortly before it expires, by the time of the server", async () => {
  const server = makeServer();
  await server.signer.path(NAME_A);

  server.clock = (HOUR - 5 * 60 - 1) * 1000; // just before the renewal time
  assert.equal(await server.signer.path(NAME_A), path(NAME_A, 1));
  assert.equal(server.calls.length, 1);

  server.clock = (HOUR - 5 * 60 + 1) * 1000; // just after it
  assert.equal(await server.signer.path(NAME_A), path(NAME_A, 2));
  assert.equal(server.calls.length, 2);
});

test("an address that has not expired is still used if signing fails near the end", async () => {
  const server = makeServer();
  await server.signer.path(NAME_A);
  server.clock = (HOUR - 60) * 1000;
  server.fail = true;
  assert.equal(await server.signer.path(NAME_A), path(NAME_A, 1));
  server.clock = (HOUR + 1) * 1000; // expired: nothing to fall back to
  assert.equal(await server.signer.path(NAME_A), null);
});

test("at most one hundred photos are signed with one call", async () => {
  const server = makeServer();
  assert.equal(SIGN_CHUNK, 100);
  const names = Array.from({ length: 250 }, (_, i) => `${i.toString(16).padStart(32, "0")}.jpg`);
  const paths = await Promise.all(names.map((n) => server.signer.path(n)));
  assert.deepEqual(
    server.calls.map((call) => call.images.length),
    [100, 100, 50],
  );
  assert.ok(paths.every((p, i) => p.startsWith(`${IMAGE_URL}${names[i]}?`)));
});

test("only names of stored photos are signed", async () => {
  const server = makeServer();
  const bad = [
    "",
    "x.jpg",
    `../${NAME_A}`,
    `${NAME_A}\n`,
    NAME_A.toUpperCase(),
    `${"a".repeat(32)}.svg`,
    null,
    undefined,
    42,
  ];
  for (const name of bad) assert.equal(await server.signer.path(name), null, String(name));
  assert.equal(server.calls.length, 0);
});

test("an answer that is not a signed address of the photo is not used", async () => {
  const server = makeServer();
  server.override = (message) => ({
    images: {
      [NAME_A]: `${IMAGE_URL}${NAME_A}`, // no signature
      [NAME_B]: `/api/other/${NAME_B}?authSig=x`, // another address
      // NAME_C is missing
    },
    expires_in: HOUR,
  });
  const result = await Promise.all([NAME_A, NAME_B, NAME_C].map((n) => server.signer.path(n)));
  assert.deepEqual(result, [null, null, null]);
});

test("an answer without a lifetime is not used", async () => {
  const server = makeServer();
  server.override = (message) => ({ images: { [NAME_A]: path(NAME_A, 1) } });
  assert.equal(await server.signer.path(NAME_A), null);
});

test("a failed call gives no address, and the next request tries again", async () => {
  const server = makeServer();
  server.fail = true;
  assert.equal(await server.signer.path(NAME_A), null);
  server.fail = false;
  assert.equal(await server.signer.path(NAME_A), path(NAME_A, 2));
  assert.equal(server.calls.length, 2);
});

test("clear forgets all addresses", async () => {
  const server = makeServer();
  await server.signer.path(NAME_A);
  server.signer.clear();
  assert.equal(await server.signer.path(NAME_A), path(NAME_A, 2));
});

test("an answer that was on the way during a restart is not kept", async () => {
  const server = makeServer();
  let release;
  server.gate = new Promise((resolve) => {
    release = resolve;
  });
  const pending = server.signer.path(NAME_A);
  await settle(); // the call has been sent, the answer is held back
  server.signer.clear(); // the connection came back while the answer was on the way
  release();
  assert.equal(await pending, path(NAME_A, 1)); // the one who asked still gets it ...
  server.gate = null;
  // ... but it is not kept: the next request signs again.
  assert.equal(await server.signer.path(NAME_A), path(NAME_A, 2));
  assert.equal(server.calls.length, 2);
});

test("renew signs again if the address that failed is the one that is kept", async () => {
  const server = makeServer();
  const first = await server.signer.path(NAME_A);
  const second = await server.signer.renew(NAME_A, first);
  assert.equal(second, path(NAME_A, 2));
  assert.equal(server.calls.length, 2);
});

test("renew gives the newer address if someone has renewed already", async () => {
  const server = makeServer();
  const first = await server.signer.path(NAME_A);
  const second = await server.signer.renew(NAME_A, first);
  assert.equal(await server.signer.renew(NAME_A, first), second);
  assert.equal(server.calls.length, 2);
});

test("photos that fail at the same moment are renewed with one call", async () => {
  const server = makeServer();
  const [a, b] = await Promise.all([server.signer.path(NAME_A), server.signer.path(NAME_B)]);
  server.calls.length = 0;
  await Promise.all([server.signer.renew(NAME_A, a), server.signer.renew(NAME_B, b)]);
  assert.equal(server.calls.length, 1);
  assert.deepEqual(server.calls[0].images, [NAME_A, NAME_B]);
});

test("photos that fail one after the other within the window are renewed with one call", async () => {
  const server = makeServer({ renewWindow: 40 });
  const [a, b, c] = await Promise.all([
    server.signer.path(NAME_A),
    server.signer.path(NAME_B),
    server.signer.path(NAME_C),
  ]);
  server.calls.length = 0;
  const renewed = [server.signer.renew(NAME_A, a)];
  await wait(10); // the browser reports every failed image on its own
  renewed.push(server.signer.renew(NAME_B, b));
  await wait(10);
  renewed.push(server.signer.renew(NAME_C, c));
  const paths = await Promise.all(renewed);
  assert.equal(server.calls.length, 1);
  assert.deepEqual(server.calls[0].images, [NAME_A, NAME_B, NAME_C]);
  assert.ok(paths.every((p) => p !== null));
});

test("photos that fail far apart are renewed with separate calls", async () => {
  const server = makeServer({ renewWindow: 5 });
  const a = await server.signer.path(NAME_A);
  const b = await server.signer.path(NAME_B);
  server.calls.length = 0;
  const first = server.signer.renew(NAME_A, a);
  await wait(30);
  const second = server.signer.renew(NAME_B, b);
  await Promise.all([first, second]);
  assert.equal(server.calls.length, 2);
});

// -- one signer for the whole page

function makeConnection() {
  const listeners = {};
  const sent = [];
  return {
    sent,
    listeners,
    addEventListener(type, listener) {
      listeners[type] = listener;
    },
    async sendMessagePromise(message) {
      sent.push(message);
      return {
        images: Object.fromEntries(
          message.images.map((n) => [n, `${IMAGE_URL}${n}?authSig=c${sent.length}`]),
        ),
        expires_in: HOUR,
      };
    },
  };
}

test("all cards on a page share the signer of the connection", async () => {
  const connection = makeConnection();
  const first = signerFor(connection);
  const second = signerFor(connection);
  assert.equal(first, second);
  assert.notEqual(signerFor(makeConnection()), first);

  // Two cards ask for the same photos at the same moment: one call.
  await Promise.all([first.path(NAME_A), second.path(NAME_A), first.path(NAME_B), second.path(NAME_B)]);
  assert.equal(connection.sent.length, 1);
});

test("after the connection is back, new addresses are asked for", async () => {
  const connection = makeConnection();
  const signer = signerFor(connection);
  assert.equal(await signer.path(NAME_A), `${IMAGE_URL}${NAME_A}?authSig=c1`);

  connection.listeners.ready(); // Home Assistant has restarted and is reachable again

  assert.equal(await signer.path(NAME_A), `${IMAGE_URL}${NAME_A}?authSig=c2`);
});

test("a connection without events still works", async () => {
  const connection = makeConnection();
  delete connection.addEventListener;
  assert.ok((await signerFor(connection).path(NAME_A)).includes("authSig"));
});

// -- loading a photo into an image

function makeImage() {
  const image = {
    sources: [],
    removed: false,
    listeners: {},
    addEventListener(type, listener) {
      image.listeners[type] = listener;
    },
    remove() {
      image.removed = true;
    },
    set src(value) {
      image.sources.push(value);
    },
  };
  return image;
}

test("a photo gets its signed address, with the base address of Home Assistant", async () => {
  const server = makeServer();
  const image = makeImage();
  showPhoto(image, NAME_A, server.signer, (p) => `https://ha.example${p}`);
  await settle();
  assert.deepEqual(image.sources, [`https://ha.example${path(NAME_A, 1)}`]);
  assert.equal(image.removed, false);
});

test("several photos of a list are signed with one call", async () => {
  const server = makeServer();
  const images = [NAME_A, NAME_B, NAME_C].map((name) => {
    const image = makeImage();
    showPhoto(image, name, server.signer);
    return image;
  });
  await settle();
  assert.equal(server.calls.length, 1);
  assert.deepEqual(
    images.map((image) => image.sources.length),
    [1, 1, 1],
  );
});

test("the preview of an uploaded photo is signed like any other", async () => {
  const server = makeServer();
  showPhoto(makeImage(), NAME_A, server.signer);
  await settle();
  const preview = makeImage();
  showPhoto(preview, NAME_C, server.signer); // the photo that was just uploaded
  await settle();
  assert.deepEqual(preview.sources, [path(NAME_C, 2)]);
});

test("a photo that cannot be loaded is signed once more", async () => {
  const server = makeServer();
  const image = makeImage();
  showPhoto(image, NAME_A, server.signer);
  await settle();

  image.listeners.error(); // for example because Home Assistant was restarted
  await settle();

  assert.deepEqual(image.sources, [path(NAME_A, 1), path(NAME_A, 2)]);
  assert.equal(image.removed, false);
});

test("a photo that fails again after the new address is removed, with no third try", async () => {
  const server = makeServer();
  const image = makeImage();
  showPhoto(image, NAME_A, server.signer);
  await settle();
  image.listeners.error();
  await settle();

  image.listeners.error();
  await settle();
  image.listeners.error();
  await settle();

  assert.equal(image.removed, true);
  assert.equal(server.calls.length, 2); // the first signing and one renewal
  assert.equal(image.sources.length, 2);
});

test("without a signed address there is no image and no fallback", async () => {
  const server = makeServer();
  server.fail = true;
  const image = makeImage();
  showPhoto(image, NAME_A, server.signer, (p) => `https://ha.example${p}`);
  await settle();
  assert.equal(image.removed, true);
  assert.deepEqual(image.sources, []);
});

test("if the new address cannot be signed, the image is removed and nothing else is used", async () => {
  const server = makeServer();
  const image = makeImage();
  showPhoto(image, NAME_A, server.signer);
  await settle();
  server.fail = true;
  image.listeners.error();
  await settle();
  assert.equal(image.removed, true);
  // Nothing but signed addresses was ever set.
  assert.ok(image.sources.every((source) => source.includes("authSig=")));
});

test("an error before there is an address only removes the image", async () => {
  const server = makeServer();
  const image = makeImage();
  showPhoto(image, NAME_A, server.signer);
  image.listeners.error(); // the signature has not arrived yet
  assert.equal(image.removed, true);
  assert.equal(server.calls.length <= 1, true);
});

test("a name that is no photo gives no image", async () => {
  const server = makeServer();
  const image = makeImage();
  showPhoto(image, "../../x.jpg", server.signer);
  await settle();
  assert.equal(image.removed, true);
  assert.equal(server.calls.length, 0);
});

test("two photos that fail after a restart are renewed together", async () => {
  const server = makeServer();
  const images = [NAME_A, NAME_B].map((name) => {
    const image = makeImage();
    showPhoto(image, name, server.signer);
    return image;
  });
  await settle();
  server.calls.length = 0;

  for (const image of images) image.listeners.error();
  await settle();

  assert.equal(server.calls.length, 1);
  assert.deepEqual(
    images.map((image) => image.sources.length),
    [2, 2],
  );
});
