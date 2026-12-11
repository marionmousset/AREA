export const fr = {
  home: { title: 'Bienvenue sur AREA' },
  settings: {
    title: 'Paramètres',
    adress: {
      title: "Changer l'adresse du serveur",
      placeholder: 'Ex : http://10.0.0.1:8080',
      button: "Enregistrer l'adresse du serveur",
      loading: 'Vérification du serveur…',
      saved: 'Adresse du serveur enregistrée.',
      unreachable:
        "Serveur injoignable. Vérifie l'adresse (avec http:// ou https://) et ta connexion.",
    },
  },
  login: {
    title: 'Connexion',
    email: {
      label: 'Email',
      placeholder: 'exemple@area.com',
    },
    password: {
      label: 'Mot de passe',
      placeholder: '*********',
    },
    button: 'Connexion',
    error: 'Erreur lors de la connexion',
    link: 'Pas de compte ? Inscris-toi',
  },
  register: {
    title: "S'inscrire",
    email: {
      label: 'Email',
      placeholder: 'exemple@area.com',
    },
    username: {
      label: "Nom d'utilisateur",
      placeholder: 'exemple',
    },
    password: {
      label: 'Mot de passe',
      placeholder: '*********',
    },
    button: "S'inscrire",
    error: "Erreur lors de l'inscription",
    success: 'Compte créé ! Vérifie tes mails pour le confirmer, puis connecte-toi.',
    link: 'Déjà un compte ? Connecte-toi',
  },
  loading: 'Chargement…',
} as const;
