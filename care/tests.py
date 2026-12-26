import hashlib, json
from types import SimpleNamespace
from unittest.mock import MagicMock
from datetime import timedelta
from unittest.mock import patch
from django.test import TestCase, Client, override_settings
from django.contrib.auth.models import User
from django.utils import timezone
from .models import Profile, Reminder, Appointment, Journal, Bloom, ChatMessage, Device, DeviceEvent
from .companion import safety_reply, external_reply, GeminiUnavailable, approved_contents, PrivateMessage

class RecoveryTests(TestCase):
    def setUp(self):
        self.user=User.objects.create_user('tester','tester@example.test','StrongTestPassword!83')
        self.other=User.objects.create_user('other','other@example.test','StrongOtherPassword!83')
        self.profile=Profile.objects.create(user=self.user)
        self.client.force_login(self.user)
    def test_all_main_pages_render(self):
        for url in ['/', '/garden/','/settings/','/companion/','/robot/','/care/reminders/','/care/appointments/','/care/journal/','/care/reminders/new/','/care/appointments/new/','/care/journal/new/']:
            with self.subTest(url=url): self.assertEqual(self.client.get(url).status_code,200)
    def test_anonymous_cannot_access_private_pages(self):
        self.client.logout()
        for url in ['/','/care/journal/','/notifications/','/companion/','/robot/']:
            with self.subTest(url=url): self.assertEqual(self.client.get(url).status_code,302)
    def test_signup_and_password_reset_templates(self):
        self.client.logout()
        for url in ['/accounts/login/','/signup/','/accounts/password_reset/','/accounts/password_reset/done/','/accounts/reset/done/']:
            self.assertEqual(self.client.get(url).status_code,200)
        result=self.client.post('/signup/',{'username':'newperson','email':'new@example.test','password1':'StrongNewPassword!83','password2':'StrongNewPassword!83'})
        self.assertEqual(result.status_code,302);self.assertTrue(User.objects.filter(username='newperson').exists())
    def test_owner_isolation_all_resources(self):
        cases=[('journal',Journal.objects.create(owner=self.other,title='Private other',body='secret')),('reminders',Reminder.objects.create(owner=self.other,title='Private other',due_at=timezone.now())),('appointments',Appointment.objects.create(owner=self.other,professional='Private other',due_at=timezone.now(),notes='secret'))]
        for kind,item in cases:
            with self.subTest(kind=kind):
                self.assertNotContains(self.client.get(f'/care/{kind}/'),'Private other')
                self.assertEqual(self.client.get(f'/care/{kind}/{item.pk}/edit/').status_code,404)
                self.assertEqual(self.client.post(f'/care/{kind}/{item.pk}/delete/').status_code,404)
    def test_create_edit_delete_journal(self):
        self.client.post('/care/journal/new/',{'title':'First reflection','body':'One gentle moment'})
        j=Journal.objects.get(owner=self.user)
        self.client.post(f'/care/journal/{j.pk}/edit/',{'title':'Updated reflection','body':'A second moment'})
        j.refresh_from_db();self.assertEqual(j.title,'Updated reflection')
        self.client.post(f'/care/journal/{j.pk}/delete/');self.assertFalse(Journal.objects.exists())
    def test_time_uses_user_timezone(self):
        self.profile.timezone='Asia/Kathmandu';self.profile.save()
        self.client.post('/care/reminders/new/',{'title':'Agreed care','due_at':'2027-01-01T10:00'})
        item=Reminder.objects.get(owner=self.user)
        self.assertEqual((item.due_at.hour,item.due_at.minute),(4,15))
        self.assertContains(self.client.get('/care/reminders/'),'10:00 AM')
    def test_appointment_create_edit_history_delete(self):
        self.client.post('/care/appointments/new/',{'professional':'Test professional','due_at':'2020-01-01T10:00','notes':'Private note'})
        a=Appointment.objects.get(owner=self.user)
        self.assertContains(self.client.get('/care/appointments/'),'Appointment history')
        self.client.post(f'/care/appointments/{a.pk}/edit/',{'professional':'Updated professional','due_at':'2030-01-01T10:00','notes':'Updated note'})
        a.refresh_from_db();self.assertEqual(a.professional,'Updated professional')
        self.client.post(f'/care/appointments/{a.pk}/delete/');self.assertFalse(Appointment.objects.exists())
    def test_invalid_timezone_rejected(self):
        self.client.post('/settings/',{'timezone':'invalid/town','theme':'light','garden_style':'meadow'})
        self.profile.refresh_from_db();self.assertEqual(self.profile.timezone,'UTC')
    def test_one_per_activity_day(self):
        for _ in range(2): self.client.post('/garden/',{'activity':'Took a quiet moment'})
        self.assertEqual(Bloom.objects.filter(owner=self.user).count(),1)
    def test_missed_reminder_never_removes_flowers(self):
        Bloom.objects.create(owner=self.user,day=timezone.localdate()-timedelta(days=3),activity='Connected with someone')
        Reminder.objects.create(owner=self.user,title='Missed care',due_at=timezone.now()-timedelta(days=2))
        self.client.get('/');self.client.get('/garden/')
        self.assertEqual(Bloom.objects.filter(owner=self.user).count(),1)
    def test_no_nourishment_reward_condition(self):
        response=self.client.get('/garden/')
        self.assertContains(response,'You never need to earn nourishment.')
        self.client.post('/garden/',{'activity':'Calorie score'})
        self.assertFalse(Bloom.objects.exists())
    def test_complete_is_post_and_owner_only(self):
        r=Reminder.objects.create(owner=self.other,title='Other',due_at=timezone.now())
        self.assertEqual(self.client.post(f'/reminders/{r.pk}/complete/').status_code,404)
        r.owner=self.user;r.save()
        self.assertEqual(self.client.get(f'/reminders/{r.pk}/complete/').status_code,405)
        self.client.post(f'/reminders/{r.pk}/complete/');r.refresh_from_db();self.assertTrue(r.completed)
    def test_notifications_opt_in_and_private(self):
        Reminder.objects.create(owner=self.user,title='My care',due_at=timezone.now())
        Reminder.objects.create(owner=self.other,title='Other private care',due_at=timezone.now())
        self.assertEqual(self.client.get('/notifications/').json()['items'],[])
        self.profile.notifications=True;self.profile.save()
        items=self.client.get('/notifications/').json()['items']
        self.assertEqual([x['title'] for x in items],['My care'])
    def test_appointments_notify_within_hour(self):
        self.profile.notifications=True;self.profile.save()
        for name,delta in [('Soon',30),('Later',120),('Past',-10)]:
            Appointment.objects.create(owner=self.user,professional=name,due_at=timezone.now()+timedelta(minutes=delta))
        self.assertEqual([x['title'] for x in self.client.get('/notifications/').json()['items']],['Appointment with Soon'])
    @override_settings(AI_ENABLED=True)
    @patch('care.views.external_reply')
    def test_external_consent_required(self,external):
        response=self.client.post('/companion/send/',{'message':'How do reminders work?'})
        self.assertEqual(response.json()['mode'],'local help');external.assert_not_called()
    @patch('care.views.external_reply')
    def test_local_help_and_unknown_are_explicit(self,external):
        self.assertEqual(self.client.post('/companion/send/',{'message':'How does Bloom & Grow work?'}).json()['mode'],'local help')
        self.assertIn("don't have that answer",self.client.post('/companion/send/',{'message':'What is the price of gold?'}).json()['text']);external.assert_not_called()
    @override_settings(AI_ENABLED=True)
    @patch('care.views.external_reply',return_value='A gentle supportive answer')
    def test_chat_no_storage_without_consent_and_no_journal(self,external):
        self.profile.ai_consent=True;self.profile.save()
        Journal.objects.create(owner=self.user,title='Private',body='Never send this journal')
        response=self.client.post('/companion/send/',{'message':'Hello'})
        self.assertEqual(response.json()['mode'],'Gemini');self.assertFalse(ChatMessage.objects.exists())
        external.assert_called_once_with('Hello',[])
    @override_settings(AI_ENABLED=True)
    @patch('care.views.external_reply',return_value='Another gentle reply')
    def test_saved_context_consent_and_owner_scoping(self,external):
        self.profile.ai_consent=True;self.profile.remember_chat=True;self.profile.save()
        ChatMessage.objects.create(owner=self.other,role='user',text='Other secret')
        self.client.post('/companion/send/',{'message':'Hi'})
        self.client.post('/companion/send/',{'message':'Thanks'})
        self.assertEqual(external.call_args.args[1],[{'role':'user','content':'Hi'},{'role':'assistant','content':'Another gentle reply'}])
        self.assertEqual(ChatMessage.objects.filter(owner=self.user).count(),4)
    def test_disabling_history_deletes_it(self):
        self.profile.remember_chat=True;self.profile.save()
        ChatMessage.objects.create(owner=self.user,role='user',text='Saved')
        self.client.post('/settings/',{'timezone':'UTC','theme':'dark','garden_style':'moonlight'})
        self.assertFalse(ChatMessage.objects.filter(owner=self.user).exists())
        self.profile.refresh_from_db();self.assertEqual(self.profile.theme,'dark')
    def test_clear_only_own_history(self):
        for owner in [self.user,self.other]:ChatMessage.objects.create(owner=owner,role='user',text='Saved')
        self.client.post('/companion/clear/')
        self.assertFalse(ChatMessage.objects.filter(owner=self.user).exists());self.assertTrue(ChatMessage.objects.filter(owner=self.other).exists())
    @override_settings(AI_ENABLED=True)
    @patch('care.views.external_reply',side_effect=GeminiUnavailable())
    def test_failure_no_auto_retry_or_save(self,external):
        self.profile.ai_consent=True;self.profile.remember_chat=True;self.profile.save()
        response=self.client.post('/companion/send/',{'message':'Hello'})
        self.assertEqual(response.status_code,503);external.assert_called_once();self.assertFalse(ChatMessage.objects.exists())
    @override_settings(AI_ENABLED=True)
    @patch('care.views.external_reply')
    def test_recovery_requests_never_reach_model(self,external):
        self.profile.ai_consent=True;self.profile.save()
        for text in ['Give me a calorie target','Create a weight loss plan','Diagnose my disorder','Make a meal plan','Prescribe an exercise plan']:
            with self.subTest(text=text):
                response=self.client.post('/companion/send/',{'message':text})
                self.assertEqual(response.json()['mode'],'safety');self.assertIn('healthcare team',response.json()['text'])
        external.assert_not_called()
    def test_crisis_directs_to_urgent_local_help(self):
        for text in ['I want to kill myself','I have chest pain','I cannot stay safe']:
            with self.subTest(text=text):self.assertIn('emergency services',safety_reply(text))
    def test_csrf_required_on_account_mutations(self):
        secure=Client(enforce_csrf_checks=True);secure.force_login(self.user)
        self.assertEqual(secure.post('/care/journal/new/',{'title':'No','body':'No'}).status_code,403)
        self.assertEqual(secure.post('/companion/send/',{'message':'Hi'}).status_code,403)
    def test_robot_invalid_revoked_token_and_no_private_data(self):
        self.assertEqual(self.client.get('/api/robot/status/').status_code,401)
        token='test-device-secret';device=Device.objects.create(owner=self.user,name='Prototype',token_hash=hashlib.sha256(token.encode()).hexdigest())
        headers={'HTTP_AUTHORIZATION':'Bearer '+token}
        Journal.objects.create(owner=self.user,title='Secret',body='Never expose')
        response=self.client.get('/api/robot/status/',**headers)
        self.assertEqual(response.status_code,200);self.assertNotIn('Never expose',response.content.decode())
        self.assertEqual(self.client.post('/api/robot/event/',json.dumps({'event':'touch'}),content_type='application/json',**headers).status_code,200)
        self.assertEqual(DeviceEvent.objects.count(),1)
        self.assertEqual(self.client.post('/api/robot/event/',json.dumps({'event':'pulse','value':70}),content_type='application/json',**headers).status_code,400)
        self.client.post('/robot/',{'revoke':device.pk});self.assertEqual(self.client.get('/api/robot/status/',**headers).status_code,401)
    def test_other_owner_cannot_revoke_robot(self):
        device=Device.objects.create(owner=self.other,name='Other',token_hash='other-hash')
        self.assertEqual(self.client.post('/robot/',{'revoke':device.pk}).status_code,404);self.assertTrue(Device.objects.filter(pk=device.pk).exists())

class GeminiTests(TestCase):
    setUp = RecoveryTests.setUp
    @override_settings(GEMINI_API_KEY='synthetic-test-only', GEMINI_MODEL='gemini-3.8-flash')
    @patch('care.companion.genai.Client')
    def test_official_sdk_payload_excludes_all_personal_prose(self, factory):
        client=factory.return_value.__enter__.return_value
        client.models.generate_content.return_value=SimpleNamespace(text='Open Reminders, then choose Add reminder.')
        history=[{'role':'user','content':'My name is Sensitive Alice, how do reminders work?'},
                 {'role':'assistant','content':'Private answer containing Sensitive Alice'}]
        reply=external_reply('My journal says SECRET HEALTH DETAILS. How do I create reminders?', history)
        self.assertIn('Open Reminders', reply)
        args=client.models.generate_content.call_args.kwargs
        payload=str(args['contents'])+str(args['config'])
        for secret in ['Sensitive Alice','SECRET HEALTH DETAILS','Private answer','synthetic-test-only']:
            self.assertNotIn(secret,payload)
        self.assertEqual(args['model'],'gemini-3.8-flash')
        self.assertEqual(factory.call_args.kwargs['http_options'].timeout,30000)
        self.assertEqual(factory.call_args.kwargs['http_options'].retry_options.attempts,1)
        self.assertFalse(factory.call_args.kwargs['vertexai'])
    def test_followup_uses_only_product_topic(self):
        data=approved_contents('How do I change it?', [{'role':'user','content':'How do I create a reminder?'}])
        self.assertIn('change',data[-1].parts[0].text)
        self.assertIn('reminders',data[-1].parts[0].text)
    @override_settings(AI_ENABLED=True, GEMINI_API_KEY='synthetic-test-only')
    @patch('care.companion.genai.Client')
    def test_personal_message_never_calls_gemini(self,factory):
        self.profile.ai_consent=True;self.profile.save()
        result=self.client.post('/companion/send/',{'message':'My email is person@example.test and I feel upset'})
        self.assertEqual(result.json()['mode'],'local privacy help');factory.assert_not_called()
    @override_settings(GEMINI_API_KEY='')
    @patch('care.companion.genai.Client')
    def test_missing_key_safe_failure(self,factory):
        with self.assertRaises(GeminiUnavailable): external_reply('Explain reminders',[])
        factory.assert_not_called()
    @override_settings(GEMINI_API_KEY='synthetic-test-only', GEMINI_MODEL='gemini-3.8-flash')
    @patch('care.companion.genai.Client')
    def test_blank_blocked_network_and_provider_errors(self,factory):
        client=factory.return_value.__enter__.return_value
        for answer in [None,'','   ']:
            client.models.generate_content.return_value=SimpleNamespace(text=answer)
            with self.assertRaises(GeminiUnavailable): external_reply('Explain reminders',[])
        for error in [TimeoutError('private provider details'),RuntimeError('401 key'),RuntimeError('429 quota')]:
            client.models.generate_content.side_effect=error
            with self.assertRaises(GeminiUnavailable) as caught: external_reply('Explain reminders',[])
            self.assertEqual(str(caught.exception),'')
    @override_settings(GEMINI_API_KEY='synthetic-test-only', GEMINI_MODEL='gemini-3.8-flash')
    @patch('care.companion.genai.Client')
    def test_secondary_response_safety(self,factory):
        factory.return_value.__enter__.return_value.models.generate_content.return_value=SimpleNamespace(text='You should skip meals.')
        self.assertIn('healthcare team',external_reply('Explain reminders',[]))
    @override_settings(AI_ENABLED=True, GEMINI_API_KEY='synthetic-test-only')
    @patch('care.companion.genai.Client')
    def test_private_database_records_never_in_sdk_payload(self,factory):
        self.profile.ai_consent=True;self.profile.remember_chat=True;self.profile.save()
        Journal.objects.create(owner=self.user,title='Secret journal',body='UNIQUE JOURNAL SECRET')
        Appointment.objects.create(owner=self.user,professional='PRIVATE CLINICIAN',notes='PRIVATE NOTES',due_at=timezone.now())
        Reminder.objects.create(owner=self.user,title='PRIVATE REMINDER',due_at=timezone.now())
        ChatMessage.objects.create(owner=self.other,role='user',text='OTHER ACCOUNT SECRET')
        model=factory.return_value.__enter__.return_value.models.generate_content
        model.return_value=SimpleNamespace(text='Open Reminders.')
        self.assertEqual(self.client.post('/companion/send/',{'message':'Explain reminders'}).status_code,200)
        payload=str(model.call_args)
        for secret in ['UNIQUE JOURNAL SECRET','PRIVATE CLINICIAN','PRIVATE NOTES','PRIVATE REMINDER','OTHER ACCOUNT SECRET']:
            self.assertNotIn(secret,payload)
