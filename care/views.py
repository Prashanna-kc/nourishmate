import hashlib, json, secrets
from datetime import timedelta
from django.conf import settings as conf
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.http import JsonResponse, HttpResponseBadRequest
from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST, require_GET
from .models import Profile, Reminder, Appointment, Journal, Bloom, ChatMessage, Device, DeviceEvent
from .forms import SignupForm, ReminderForm, AppointmentForm, JournalForm, ProfileForm
from .companion import safety_reply, local_reply, external_reply, GeminiUnavailable, PrivateMessage, PRIVACY_REPLY
ACTIVITIES = ['Took a quiet moment','Connected with someone','Followed my agreed care']
RESOURCES = {'reminders': (Reminder, ReminderForm), 'appointments': (Appointment, AppointmentForm), 'journal': (Journal, JournalForm)}
def signup(request):
    form = SignupForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = form.save(); Profile.objects.create(user=user); login(request,user)
        return redirect('dashboard')
    return render(request,'registration/signup.html',{'form':form})
@login_required
def dashboard(request):
    now = timezone.now()
    return render(request,'care/dashboard.html',{'reminders': Reminder.objects.filter(owner=request.user,completed=False)[:4], 'appointments':Appointment.objects.filter(owner=request.user,due_at__gte=now)[:3], 'entries':Journal.objects.filter(owner=request.user)[:3], 'blooms':Bloom.objects.filter(owner=request.user)[:9], 'bloom_count':Bloom.objects.filter(owner=request.user).count()})
@login_required
def listing(request, kind):
    if kind not in RESOURCES: return HttpResponseBadRequest()
    Model, _ = RESOURCES[kind]
    items = Model.objects.filter(owner=request.user)
    ctx = {'kind':kind,'items':items,'title':kind.title()}
    if kind == 'appointments':
        ctx['items'] = items.filter(due_at__gte=timezone.now())
        ctx['past'] = items.filter(due_at__lt=timezone.now()).order_by('-due_at')
    return render(request,'care/list.html',ctx)
@login_required
def edit(request,kind,pk=None):
    if kind not in RESOURCES: return HttpResponseBadRequest()
    Model, Form = RESOURCES[kind]
    item = get_object_or_404(Model,owner=request.user,pk=pk) if pk else None
    form = Form(request.POST or None,instance=item)
    if request.method == 'POST' and form.is_valid():
        item = form.save(commit=False); item.owner=request.user; item.save()
        messages.success(request,'Saved. A small step, at your own pace.')
        return redirect('listing',kind=kind)
    return render(request,'care/form.html',{'form':form,'title':('Edit ' if pk else 'Add ') + kind.rstrip('s'), 'kind':kind})
@login_required
@require_POST
def delete(request,kind,pk):
    if kind not in RESOURCES: return HttpResponseBadRequest()
    Model,_ = RESOURCES[kind]
    get_object_or_404(Model,owner=request.user,pk=pk).delete()
    messages.success(request,'Deleted.')
    return redirect('listing',kind=kind)
@login_required
@require_POST
def complete(request,pk):
    item=get_object_or_404(Reminder,owner=request.user,pk=pk)
    item.completed=True; item.save(update_fields=['completed'])
    messages.success(request,'Thank you for checking in. There is no pressure to do more.')
    return redirect('listing',kind='reminders')
@login_required
def garden(request):
    if request.method=='POST':
        activity=request.POST.get('activity')
        if activity not in ACTIVITIES: return HttpResponseBadRequest('Unknown activity')
        _,created=Bloom.objects.get_or_create(owner=request.user,day=timezone.localdate(),activity=activity)
        messages.success(request,'A new flower is yours to keep.' if created else 'This activity already has a flower today. All your flowers are yours to keep.')
        return redirect('garden')
    all_blooms=Bloom.objects.filter(owner=request.user)
    return render(request,'care/garden.html',{'blooms':all_blooms[:60], 'bloom_count':all_blooms.count(), 'activities':ACTIVITIES, 'today_activities':list(all_blooms.filter(day=timezone.localdate()).values_list('activity',flat=True))})
@login_required
def settings_view(request):
    form=ProfileForm(request.POST or None,instance=request.care_profile)
    if request.method=='POST' and form.is_valid():
        with transaction.atomic():
            profile=form.save()
            if not profile.remember_chat: ChatMessage.objects.filter(owner=request.user).delete()
        messages.success(request,'Your preferences are saved.')
        return redirect('settings')
    return render(request,'care/settings.html',{'form':form})
@login_required
def chat(request):
    history=ChatMessage.objects.filter(owner=request.user) if request.care_profile.remember_chat else []
    return render(request,'care/chat.html',{'history':history,'ai_enabled':conf.AI_ENABLED})
@login_required
@require_POST
def chat_send(request):
    text=request.POST.get('message','').strip()
    if not text or len(text)>2000: return JsonResponse({'error':'Please write between 1 and 2,000 characters.'},status=400)
    profile=request.care_profile
    answer=safety_reply(text)
    mode='safety'
    if not answer:
        if conf.AI_ENABLED and profile.ai_consent:
            recent=list(ChatMessage.objects.filter(owner=request.user).order_by('-id')[:12]) if profile.remember_chat else []
            history=[{'role':m.role,'content':m.text} for m in reversed(recent)]
            try:
                answer=external_reply(text,history); mode='Gemini'
                if not isinstance(answer,str) or not answer.strip(): raise ValueError('Empty response')
            except PrivateMessage:
                answer=PRIVACY_REPLY; mode='local privacy help'
            except (GeminiUnavailable, OSError, ValueError):
                return JsonResponse({'error':'Gemini is unavailable right now. Your draft is still here and this exchange was not saved. Please check the server setup or try again later. Requests may incur charges; we do not automatically retry. Local help is available by turning off Gemini consent in Settings.'},status=503)
        else:
            answer=local_reply(text); mode='local help'
    if profile.remember_chat:
        ChatMessage.objects.bulk_create([ChatMessage(owner=request.user,role='user',text=text),ChatMessage(owner=request.user,role='assistant',text=answer)])
    return JsonResponse({'text':answer,'mode':mode})
@login_required
@require_POST
def clear_chat(request):
    ChatMessage.objects.filter(owner=request.user).delete()
    return redirect('chat')
@login_required
@require_GET
def notifications(request):
    if not request.care_profile.notifications: return JsonResponse({'items':[]})
    now=timezone.now(); items=[]
    for r in Reminder.objects.filter(owner=request.user,completed=False,due_at__lte=now):
        items.append({'id':f'r{r.pk}', 'title':r.title, 'kind':'Gentle reminder'})
    for a in Appointment.objects.filter(owner=request.user,due_at__gte=now,due_at__lte=now+timedelta(hours=1)):
        items.append({'id':f'a{a.pk}', 'title':f'Appointment with {a.professional}', 'kind':'Upcoming appointment'})
    return JsonResponse({'items':items})
@login_required
def robot(request):
    token=None
    if request.method=='POST':
        if request.POST.get('revoke'):
            get_object_or_404(Device,owner=request.user,pk=request.POST['revoke']).delete()
            return redirect('robot')
        name=request.POST.get('name','').strip()
        if not name or len(name)>80: return HttpResponseBadRequest('Use a device name of 1 to 80 characters.')
        token=secrets.token_urlsafe(32)
        Device.objects.create(owner=request.user,name=name,token_hash=hashlib.sha256(token.encode()).hexdigest())
    response=render(request,'care/robot.html',{'token':token,'devices':Device.objects.filter(owner=request.user)})
    response['Cache-Control']='no-store'
    return response
def authenticate_device(request):
    header=request.headers.get('Authorization','')
    if not header.startswith('Bearer ') or len(header)>200: return None
    return Device.objects.filter(token_hash=hashlib.sha256(header[7:].encode()).hexdigest()).first()
@require_GET
def robot_status(request):
    device=authenticate_device(request)
    if not device: return JsonResponse({'error':'Invalid device token'},status=401)
    # No journals, appointment details, or reminder titles leave this endpoint.
    return JsonResponse({'status':'connected','protocol_version':1,'message':'Small steps. Gentle reminders. A little support every day.'})
@csrf_exempt
@require_POST
def robot_event(request):
    device=authenticate_device(request)
    if not device: return JsonResponse({'error':'Invalid device token'},status=401)
    try: data=json.loads(request.body)
    except (ValueError,UnicodeDecodeError): return JsonResponse({'error':'Invalid JSON'},status=400)
    if not isinstance(data,dict) or set(data)!={'event'} or data['event'] not in ['ping','touch']:
        return JsonResponse({'error':'Only ping and touch events are supported; do not submit medical or sensor data.'},status=400)
    DeviceEvent.objects.create(device=device,event=data['event'])
    device.last_seen=timezone.now(); device.save(update_fields=['last_seen'])
    return JsonResponse({'accepted':True})
