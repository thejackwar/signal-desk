// The only settings of the waiting list page.
// The form stays closed until OWNER and CONTACT are filled in: the privacy note must say who holds
// the addresses and how to reach them. Both are shown publicly.
window.WAITLIST = {
  OWNER: "",      // your name or business name
  CONTACT: "",    // a public email address for "take me off the list" requests
  // Same Supabase project as docs/account.js (public by design). The list itself can't be read with this key.
  URL: "https://fcbgxiafnbtrtxxhegbu.supabase.co",
  KEY: "sb_publishable_DfmNbJR3E-H5dW8mru2JUA_f6kNIQkh",
};
