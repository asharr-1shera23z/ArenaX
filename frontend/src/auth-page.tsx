import { useState } from 'react'
import { ArrowRight, Eye, EyeOff } from 'lucide-react'
import { Link, Navigate, useNavigate, useSearchParams } from 'react-router-dom'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { api, useApi } from './api'
import { useSession } from './session'
import { ErrorState, Loading } from './ui'

const signupSchema = z.object({email:z.email().max(200),password:z.string().min(12,'Use at least 12 characters').max(128),
  display_name:z.string().trim().min(1,'Enter a display name').max(80),gamer_tag:z.string().regex(/^[a-z0-9_-]{2,50}$/,'Use 2–50 lowercase letters, digits, hyphens or underscores')})
const loginSchema = signupSchema.pick({email:true,password:true}).extend({password:z.string().min(1,'Enter your password').max(128)})
type AuthFields = z.infer<typeof signupSchema>

export function AuthPage({signup = false}: {signup?:boolean}) {
  const {login,session} = useSession()
  const navigate = useNavigate()
  const [params] = useSearchParams()
  const next = params.get('next') || '/app'
  const redirect = /^\/(?!\/)(app(?:\/[a-z0-9/-]*)?|tournaments\/\d+)$/.test(next) ? next : '/app'
  const [visible,setVisible] = useState(false)
  const [error,setError] = useState<unknown>(null)
  const form = useForm<AuthFields>({resolver:zodResolver(signup ? signupSchema : loginSchema) as never})
  const configuration = useApi<{signup_open:boolean}>('/config')
  if (session) return <Navigate to={redirect} replace/>
  if (signup && configuration.isLoading) return <main className="container public-page"><Loading/></main>
  if (signup && !configuration.data?.signup_open) return <Navigate to="/login" replace/>
  async function submit(values:AuthFields) {
    setError(null)
    try {
      if (signup) await api('/auth/signup',{method:'POST',body:values})
      await login(values.email,values.password)
      navigate(redirect,{replace:true})
    } catch (cause) {setError(cause)}
  }
  return <main className="auth"><div className="auth-art" role="img" aria-label="ArenaX chrome emblem and wordmark"/>
    <div className="auth-main"><form className="auth-form" onSubmit={form.handleSubmit(submit)} noValidate>
      <div className="eyebrow">ArenaX account</div><h1>{signup ? 'Join the arena' : 'Welcome back'}</h1>
      <p>{signup ? 'Create a player profile to enter tournaments and build a team.' : 'Sign in to your competitive workspace.'}</p>
      {signup && <><label className="field"><span>Display name</span><input placeholder="Your display name" autoComplete="nickname" {...form.register('display_name')}/><small>{form.formState.errors.display_name?.message}</small></label>
        <label className="field"><span>Gamer tag</span><input placeholder="your_gamer_tag" {...form.register('gamer_tag')}/><small>{form.formState.errors.gamer_tag?.message}</small></label></>}
      <label className="field"><span>Email address</span><input type="email" autoComplete="email" placeholder="you@example.com" {...form.register('email')}/><small>{form.formState.errors.email?.message}</small></label>
      <label className="field"><span>Password</span><span className="field-inline"><input type={visible ? 'text' : 'password'} autoComplete={signup ? 'new-password' : 'current-password'} {...form.register('password')}/>
        <button type="button" className="icon-button" aria-label={visible ? 'Hide password' : 'Show password'} onClick={() => setVisible(v => !v)}>{visible ? <EyeOff size={18}/> : <Eye size={18}/>}</button></span><small>{form.formState.errors.password?.message}</small></label>
      {error != null && <ErrorState error={error}/>}
      <button className="btn primary" disabled={form.formState.isSubmitting}>{form.formState.isSubmitting ? 'Please wait…' : signup ? 'Create account' : 'Sign in'}<ArrowRight size={16}/></button>
      {configuration.data?.signup_open && <p>{signup ? 'Already registered?' : 'New to ArenaX?'} <Link className="btn quiet" to={signup ? '/login' : '/signup'}>{signup ? 'Sign in' : 'Create account'}</Link></p>}
    </form></div>
  </main>
}
