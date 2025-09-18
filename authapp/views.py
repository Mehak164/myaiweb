import openai
from django.conf import settings
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
import csv
from .models import Conversation, ChatMessage
from openai import OpenAI
from openai import OpenAI, APIError, RateLimitError

# Create OpenRouter client
client = OpenAI(
    base_url="https://openrouter.ai/api/v1",
    api_key=settings.OPENROUTER_API_KEY   # from .env
  )


def signup_view(request):
    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        email = request.POST.get('email', '').strip()
        password = request.POST.get('password', '')

        if not username:
            messages.error(request, "Enter your name")
        elif not email or '@' not in email:
            messages.error(request, "Enter a valid email")
        elif len(password) < 8:
            messages.error(request, "Password must be at least 8 characters")
        elif User.objects.filter(username=username).exists():
            messages.error(request, "Username already exists")
        elif User.objects.filter(email=email).exists():
            messages.error(request, "Email already registered")
        else:
            User.objects.create_user(username=username, email=email, password=password)
            messages.success(request, "Signup successful! Please login.")
            return redirect('login')

    return render(request, 'authapp/signup.html')


def login_view(request):
    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')

        user = authenticate(request, username=username, password=password)
        if user:
            login(request, user)
            return redirect('dashboard')
        else:
            messages.error(request, "Invalid username or password")

    return render(request, 'authapp/login.html')


def logout_view(request):
    logout(request)
    return redirect('login')


@login_required
def dashboard_view(request):
    conversations = Conversation.objects.filter(user=request.user).order_by('-created_at')
    selected_conversation = None
    messages_list = []

    conversation_id = request.GET.get("conversation_id")
    if conversation_id:
        selected_conversation = Conversation.objects.filter(id=conversation_id, user=request.user).first()
        if selected_conversation:
            messages_list = selected_conversation.messages.order_by('created_at')

    return render(request, 'authapp/dashboard.html', {
        'user': request.user,
        'conversations': conversations,
        'selected_conversation': selected_conversation,
        'messages_list': messages_list,
    })


@login_required
def new_chat(request):
    conversation = Conversation.objects.create(
        user=request.user,
        title="New Chat"
    )
    return redirect(f'/dashboard/?conversation_id={conversation.id}')


@login_required
def delete_chat(request, conversation_id):
    conversation = get_object_or_404(Conversation, id=conversation_id, user=request.user)
    conversation.delete()
    return redirect('dashboard')  


@login_required
def export_chat(request):
    conversations = Conversation.objects.filter(user=request.user).order_by('-created_at')

    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="chat_history.csv"'

    writer = csv.writer(response)
    writer.writerow(['Conversation', 'Role', 'Message', 'Date'])

    for conv in conversations:
        for msg in conv.messages.order_by('created_at'):
            writer.writerow([
                conv.title,
                msg.role,
                msg.content,
                msg.created_at.strftime('%Y-%m-%d %H:%M:%S')
            ])

    return response

@login_required
def logout_view(request):
    logout(request)
    return redirect('login')
    

@login_required
def ask_gpt(request):
    if request.method == "POST":
        question = request.POST.get("question")
        conversation_id = request.POST.get("conversation_id")

        if question:
            conversation = None
            if conversation_id:
                conversation = Conversation.objects.filter(id=conversation_id, user=request.user).first()
            if not conversation:
                conversation = Conversation.objects.create(user=request.user, title="New Chat")

            # Save user message
            ChatMessage.objects.create(conversation=conversation, role="user", content=question)

            # --- Rename conversation automatically if it's still "New Chat"
            if conversation.title == "New Chat":
                conversation.title = question[:50]   
                conversation.save()

            # Call OpenRouter
            from openai import OpenAI
            client = OpenAI(
                base_url="https://openrouter.ai/api/v1",
                api_key=settings.OPENROUTER_API_KEY
            )
            try:
                messages_history = [
                    {"role": msg.role if msg.role != "bot" else "assistant", "content": msg.content}
                    for msg in conversation.messages.order_by('created_at')
                ]
                response = client.chat.completions.create(
                    model="mistralai/mistral-7b-instruct",
                    messages=messages_history
                )
                answer = response.choices[0].message.content
            except Exception as e:
                answer = f"⚠️ Error occurred: {str(e)}"

            # Save bot response
            ChatMessage.objects.create(conversation=conversation, role="assistant", content=answer)

        return redirect(f'/dashboard/?conversation_id={conversation.id}')

    return redirect('dashboard')
