import axios from 'axios';
export const api=axios.create({baseURL:import.meta.env.VITE_API_URL||'http://localhost:8000/api/v1'});
api.interceptors.request.use(c=>{const token=localStorage.getItem('constructai_token');if(token)c.headers.Authorization=`Bearer ${token}`;return c});
export async function login(email:string,password:string){const body=new URLSearchParams({username:email,password});const r=await api.post('/auth/login',body);localStorage.setItem('constructai_token',r.data.access_token);return r.data}
