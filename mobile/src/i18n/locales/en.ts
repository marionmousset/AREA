export const en = {
  home: { title: 'Welcome to AREA' },
  settings: {
    title: 'Settings',
    adress: {
      title: 'Change the server address',
      placeholder: 'e.g. http://10.0.0.1:8080',
      button: 'Save the server address',
      loading: 'Checking the server…',
      saved: 'Server address saved.',
      unreachable:
        "Can't reach the server. Check the address (with http:// or https://) and your connection.",
    },
  },
  login: {
    title: 'Login',
    email: {
      label: 'Email',
      placeholder: 'example@area.com',
    },
    password: {
      label: 'Password',
      placeholder: '*********',
    },
    button: 'Login',
    error: 'Login failed',
    link: 'No account? Sign up',
  },
  register: {
    title: 'Register',
    email: {
      label: 'Email',
      placeholder: 'example@area.com',
    },
    username: {
      label: 'Username',
      placeholder: 'example',
    },
    password: {
      label: 'Password',
      placeholder: '*********',
    },
    button: 'Register',
    error: 'Registration failed',
    success: 'Account created! Check your email to confirm it, then log in.',
    link: 'Already have an account? Login',
  },
  loading: 'Loading…',
} as const;
