from flask import Flask, render_template, request, redirect, url_for, session, flash, abort
from supabase import create_client, Client
import os
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
app.secret_key = os.urandom(24)

url: str = os.environ.get("SUPABASE_URL")
key: str = os.environ.get("SUPABASE_KEY")
supabase: Client = create_client(url, key)

def log_debug(msg):
    with open("debug.log", "a") as f:
        f.write(str(msg) + "\n")

def get_client():
    token = session.get('access_token')
    if token:
        try:
            client = create_client(url, key)
            client.auth.set_session(token, session.get('refresh_token', ''))
            return client
        except Exception as e:
            log_debug(f"get_client error: {e}")
            return supabase # Fallback? No, fallback to anon means no auth context.
            # But better than crashing?
            # If set_session fails, token is bad.
    return supabase

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/verified-sites')
def verified_sites():
    try:
        res = get_client().table('verified_sites').select('*').order('registered_at', desc=True).execute()
        sites = res.data
    except Exception as e:
        flash(f"Error fetching sites: {e}", "danger")
        sites = []
    return render_template('verified_sites.html', sites=sites)

def get_user_role():
    if 'user' not in session: return 'guest'
    if 'role' in session: return session['role'] # Cache role in session
    try:
        res = get_client().table('profiles').select('role').eq('id', session['user']).single().execute()
        role = res.data.get('role', 'user')
        session['role'] = role
        return role
    except Exception as e:
        log_debug(f"get_user_role error: {e}")
        return 'guest'

def is_admin():
    return get_user_role() == 'admin'

def is_reviewer():
    return get_user_role() in ['admin', 'reviewer']

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        try:
            res = supabase.auth.sign_up({"email": email, "password": password})
            flash("Registration successful! Please check your email.", "success")
            return redirect(url_for('login'))
        except Exception as e:
            flash(str(e), "danger")
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        try:
            res = supabase.auth.sign_in_with_password({"email": email, "password": password})
            session['user'] = res.user.id
            session['access_token'] = res.session.access_token
            session['refresh_token'] = res.session.refresh_token
            # Cache role immediately
            try:
                role_res = supabase.table('profiles').select('role').eq('id', res.user.id).single().execute()
                session['role'] = role_res.data.get('role', 'user')
            except:
                session['role'] = 'user'
                
            flash("Login successful!", "success")
            return redirect(url_for('dashboard'))
        except Exception as e:
            flash(str(e), "danger")
    return render_template('login.html')

@app.route('/logout')
def logout():
    supabase.auth.sign_out()
    session.clear()
    flash("Logged out.", "info")
    return redirect(url_for('index'))

@app.route('/dashboard')
def dashboard():
    if 'user' not in session:
        return redirect(url_for('login'))
    
    try:
        # Fetch stats
        # These tables are public read, so generic client is fine
        verified_res = supabase.table('verified_sites').select('*', count='exact').execute()
        verified_count = verified_res.count if verified_res.count is not None else 0
        
        reports_res = supabase.table('reports').select('*', count='exact').execute()
        reports_count = reports_res.count if reports_res.count is not None else 0
        
        users_res = supabase.table('profiles').select('*', count='exact').execute()
        users_count = users_res.count if users_res.count is not None else 0
    except Exception as e:
        print(f"Error fetching stats: {e}")
        verified_count = "-"
        reports_count = "-"
        users_count = "-"

    return render_template('dashboard.html', 
                           verified_count=verified_count, 
                           reports_count=reports_count, 
                           users_count=users_count, # Make sure to pass this if dashboard uses it
                           user_role=get_user_role())

@app.route('/report', methods=['GET', 'POST'])
def report():
    # Allow public access
        
    if request.method == 'POST':
        url_to_report = request.form.get('url')
        content = request.form.get('content')
        
        # Determine score and reporter
        if 'user' in session:
            reporter_id = session['user']
            try:
                score = int(request.form.get('score', 50))
            except:
                score = 50
        else:
            reporter_id = None # Ensure DB allows null, or handle error
            score = 50

        try:
            data = {
                "url": url_to_report,
                "content": content,
                "status": "Reported",
                "assessed_score": score  # Add score to initial report
            }
            if reporter_id:
                data["reporter_id"] = reporter_id
            
            # Use appropriate client
            if reporter_id:
                get_client().table('reports').insert(data).execute()
            else:
                # Use anon client for guests
                supabase.table('reports').insert(data).execute()
                
            flash("Report submitted successfully!", "success")
            return redirect(url_for('index')) # Redirect to home or stay? User said 'Manage Reports' is for users.
        except Exception as e:
            flash(f"Error submitting report: {e}", "danger")
            
    return render_template('report.html')

@app.route('/admin/reports')
@app.route('/admin/reports')
def admin_reports():
    if not is_reviewer():
        abort(403)
        
    status_filter = request.args.get('status', 'Reported')
    try:
        # Use auth client
        res = get_client().table('reports').select('*').eq('status', status_filter).order('created_at', desc=True).execute()
        reports = res.data
        
        # Manually join reporter emails
        if reports:
            reporter_ids = list(set([r['reporter_id'] for r in reports if r.get('reporter_id')]))
            if reporter_ids:
                try:
                    p_res = get_client().table('profiles').select('id, email').in_('id', reporter_ids).execute()
                    email_map = {p['id']: p['email'] for p in p_res.data}
                    for r in reports:
                        r['reporter_email'] = email_map.get(r['reporter_id'])
                except Exception as ex:
                    print(f"Error fetching emails: {ex}")
                    
    except Exception as e:
        flash(f"Error fetching reports: {e}", "danger")
        reports = []
    
    return render_template('admin_reports.html', reports=reports, current_status=status_filter)

@app.route('/admin/report/<id>', methods=['GET'])
def admin_report_detail(id):
    if not is_reviewer():
        abort(403)
        
    try:
        res = get_client().table('reports').select('*').eq('id', id).single().execute()
        report = res.data
        
        if report.get('reporter_id'):
            try:
                p_res = get_client().table('profiles').select('email').eq('id', report['reporter_id']).single().execute()
                report['reporter_email'] = p_res.data.get('email')
            except:
                pass
                
        return render_template('admin_report_detail.html', report=report)
    except Exception as e:
        flash(f"Error fetching report: {e}", "danger")
        return redirect(url_for('admin_reports'))

@app.route('/admin/report/<id>/update', methods=['POST'])
def admin_report_update(id):
    if not is_reviewer():
        abort(403)
        
    status = request.form.get('status')
    score = request.form.get('score')
    note = request.form.get('note')
    
    update_data = {}
    if status is not None: update_data['status'] = status
    if score and score.strip(): update_data['assessed_score'] = int(score)
    if note is not None: update_data['note'] = note
    
    update_data['verifier_id'] = session['user']
    update_data['updated_at'] = "now()"
    
    try:
        get_client().table('reports').update(update_data).eq('id', id).execute()
        flash("Report updated successfully.", "success")
    except Exception as e:
        flash(f"Error updating report: {e}", "danger")

    return redirect(url_for('admin_reports', status=status)) # Return to the list of that status

@app.route('/admin/users')
def admin_users():
    if not is_admin():
        abort(403)
        
    query = request.args.get('q')
    db_query = get_client().table('profiles').select('*').order('email')
    
    if query:
        db_query = db_query.ilike('email', f'%{query}%')
        
    try:
        res = db_query.execute()
        users = res.data
    except Exception as e:
        flash(f"Error fetching users: {e}", "danger")
        users = []
        
    # Filter out current user to prevent self-demotion lockout? Optionally.
    return render_template('admin_users.html', users=users)

@app.route('/admin/user/<id>/role', methods=['POST'])
def admin_user_role(id):
    if not is_admin():
        abort(403)
    
    new_role = request.form.get('role')
    if new_role not in ['user', 'reviewer', 'admin']:
        flash("Invalid role", "danger")
        return redirect(url_for('admin_users'))
        
    try:
        get_client().table('profiles').update({'role': new_role}).eq('id', id).execute()
        flash(f"User role updated to {new_role}", "success")
    except Exception as e:
        flash(f"Error updating role: {e}", "danger")
        
    return redirect(url_for('admin_users'))

if __name__ == '__main__':
    app.run(debug=True)
