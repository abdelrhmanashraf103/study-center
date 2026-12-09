// Connects the app to Firebase (Auth + Firestore). Loaded as an ES module by index.html.
import { firebaseConfig } from './firebase-config.js';

const V = '10.14.1';
const B = `https://www.gstatic.com/firebasejs/${V}/`;
const emit = d => { window.sccBackend = d; dispatchEvent(new CustomEvent('scc-backend', { detail: d })); };

if (!firebaseConfig || !firebaseConfig.apiKey || String(firebaseConfig.apiKey).startsWith('PASTE')) {
  emit({ db: null });
} else {
  const [{ initializeApp }, A, fs] = await Promise.all([
    import(B + 'firebase-app.js'), import(B + 'firebase-auth.js'), import(B + 'firebase-firestore.js')
  ]);
  const app = initializeApp(firebaseConfig);
  let F;
  try { F = fs.initializeFirestore(app, { localCache: fs.persistentLocalCache({ tabManager: fs.persistentMultipleTabManager() }) }); }
  catch { F = fs.getFirestore(app); }
  const auth = A.getAuth(app);

  const wrapDoc = s => ({ id: s.id, exists: s.exists(), data: () => s.data(), metadata: { fromCache: s.metadata.fromCache } });
  const docRef = p => {
    const r = fs.doc(F, p);
    return {
      set: d => fs.setDoc(r, d),
      get: async () => wrapDoc(await fs.getDoc(r)),
      delete: () => fs.deleteDoc(r),
      onSnapshot: (n, e) => fs.onSnapshot(r, s => n(wrapDoc(s)), e)
    };
  };
  const query = (path, cons = []) => ({
    orderBy: (f, d) => query(path, [...cons, fs.orderBy(f, d || 'asc')]),
    limit: n => query(path, [...cons, fs.limit(n)]),
    onSnapshot: (n, e) => fs.onSnapshot(fs.query(fs.collection(F, path), ...cons),
      s => n({ docs: s.docs.map(d => ({ id: d.id, exists: true, data: () => d.data() })), metadata: { fromCache: s.metadata.fromCache } }), e),
    add: d => fs.addDoc(fs.collection(F, path), d),
    doc: id => docRef(path + '/' + id)
  });
  const db = { doc: docRef, collection: p => query(p) };

  const provider = new A.GoogleAuthProvider();
  provider.setCustomParameters({ prompt: 'select_account' });
  emit({
    db,
    onAuth: cb => A.onAuthStateChanged(auth, u => cb(u && { uid: u.uid, email: u.email, name: u.displayName })),
    signIn: async () => {
      try { await A.signInWithPopup(auth, provider); }
      catch (e) {
        if (/popup-blocked|operation-not-supported|popup-closed/.test(e.code || '')) return A.signInWithRedirect(auth, provider);
        throw e;
      }
    },
    signOut: () => A.signOut(auth)
  });
}
