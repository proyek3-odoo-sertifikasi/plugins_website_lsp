# -*- coding: utf-8 -*-
from odoo import http
from odoo.http import request
from odoo.exceptions import ValidationError
from odoo.addons.auth_signup.models.res_users import SignupError
from odoo.addons.portal.controllers.portal import CustomerPortal
from odoo.addons.website.controllers.main import Website
import re


class LSPSignupController(http.Controller):
    
    @http.route('/web/signup', type='http', auth='public', website=True)
    @http.route('/web/signup/', type='http', auth='public', website=True)
    def signup_page(self, **kwargs):
        """Display signup form"""
        values = {
            'form_data': {},
            'errors': [],
            'success_message': False,
            'schools': [
                ('smk_negeri_1_rembang', 'SMK Negeri 1 Rembang'),
                ('other', 'Sekolah Lain'),
            ],
            'majors_smk': [
                ('bdp', 'Bisnis Daring dan Pemasaran (BDP)'),
                ('rpl', 'Rekayasa Perangkat Lunak (RPL)'),
                ('tbsm', 'Teknik dan Bisnis Sepeda Motor (TBSM)'),
            ],
            'genders': [
                ('male', 'Laki-laki'),
                ('female', 'Perempuan'),
            ],
            'active_step': 'daftar',
        }
        return request.render('plugins_website_lsp.signup_template', values)
    
    @http.route('/web/signup/submit', type='http', auth='public', website=True, methods=['POST'])
    def signup_submit(self, **post):
        """Handle signup form submission"""
        try:
            # Extract form data
            email = post.get('email', '').strip()
            password = post.get('password', '').strip()
            confirm_password = post.get('confirm_password', '').strip()
            full_name = post.get('full_name', '').strip()
            nik = post.get('nik', '').strip()
            nisn = post.get('nisn', '').strip()
            place_of_birth = post.get('place_of_birth', '').strip()
            date_of_birth = post.get('date_of_birth', '')
            gender = post.get('gender', '')
            phone = post.get('phone', '').strip()
            address = post.get('address', '').strip()
            school = post.get('school', '')
            major_smk = post.get('major_smk', '')
            major_other = post.get('major_other', '').strip()
            
            # Validation
            errors = []
            
            # Email validation
            if not email:
                errors.append('Email tidak boleh kosong')
            elif not self._is_valid_email(email):
                errors.append('Format email tidak valid')
            
            # Check email uniqueness
            existing_user = request.env['res.users'].sudo().search_count([
                ('login', '=', email)
            ])
            if existing_user:
                errors.append('Email sudah terdaftar')
            
            existing_student = request.env['lsp.student'].sudo().search_count([
                ('email', '=', email)
            ])
            if existing_student:
                errors.append('Email sudah terdaftar sebagai siswa')
            
            # Password validation
            if not password:
                errors.append('Password tidak boleh kosong')
            elif len(password) < 6:
                errors.append('Password minimal 6 karakter')
            elif password != confirm_password:
                errors.append('Password dan konfirmasi password tidak cocok')
            
            # Full name validation
            if not full_name:
                errors.append('Nama lengkap tidak boleh kosong')
            
            # NIK validation
            if not nik:
                errors.append('NIK tidak boleh kosong')
            elif not nik.isdigit() or len(nik) != 16:
                errors.append('NIK harus 16 digit angka')
            
            # Gender validation
            if not gender or gender not in ['male', 'female']:
                errors.append('Jenis kelamin harus dipilih')
            
            # School validation
            if not school or school not in ['smk_negeri_1_rembang', 'other']:
                errors.append('Sekolah harus dipilih')
            
            # Major validation
            if school == 'smk_negeri_1_rembang' and not major_smk:
                errors.append('Jurusan SMK harus dipilih')
            elif school == 'other' and not major_other:
                errors.append('Jurusan sekolah harus diisi')
            
            if errors:
                return request.render('plugins_website_lsp.signup_template', {
                    'errors': errors,
                    'form_data': post,
                    'schools': [
                        ('smk_negeri_1_rembang', 'SMK Negeri 1 Rembang'),
                        ('other', 'Sekolah Lain'),
                    ],
                    'majors_smk': [
                        ('bdp', 'Bisnis Daring dan Pemasaran (BDP)'),
                        ('rpl', 'Rekayasa Perangkat Lunak (RPL)'),
                        ('tbsm', 'Teknik dan Bisnis Sepeda Motor (TBSM)'),
                    ],
                    'genders': [
                        ('male', 'Laki-laki'),
                        ('female', 'Perempuan'),
                    ],
                    'active_step': 'daftar',
                })
            
            # Create partner and user with sudo
            env = request.env

            # Create res.partner
            partner = env['res.partner'].sudo().create({
                'name': full_name,
                'email': email,
                'phone': phone,
                'type': 'contact',
            })

            # Use Odoo's signup method
            values = {
                'login': email,
                'name': full_name,
                'email': email,
                'password': password,
            }

            # This creates a portal user automatically
            new_user = request.env['res.users'].sudo()._signup_create_user(values)
            
            # Update partner info
            new_user.partner_id.sudo().write({
                'phone': phone,
            })
            
            # Create lsp.student
            student_data = {
                'user_id': new_user.id,
                'email': email,
                'full_name': full_name,
                'nik': nik,
                'nisn': nisn or False,
                'place_of_birth': place_of_birth or False,
                'date_of_birth': date_of_birth or False,
                'gender': gender,
                'phone': phone or False,
                'address': address or False,
                'school': school,
            }
            
            if school == 'smk_negeri_1_rembang':
                student_data['major_smk'] = major_smk
            else:
                student_data['major_other'] = major_other
            
            student = env['lsp.student'].sudo().create(student_data)
            
            # Authenticate user directly so they do not need to log in manually (Odoo 18/19 signature)
            credential = {'login': email, 'password': password, 'type': 'password'}
            request.session.authenticate(request.env, credential)
            return request.redirect('/my/registrasi/dokumen')
            
        except ValidationError as e:
            errors = [e.name or str(e)]
            return request.render('plugins_website_lsp.signup_template', {
                'errors': errors,
                'form_data': post,
                'schools': [
                    ('smk_negeri_1_rembang', 'SMK Negeri 1 Rembang'),
                    ('other', 'Sekolah Lain'),
                ],
                'majors_smk': [
                    ('bdp', 'Bisnis Daring dan Pemasaran (BDP)'),
                    ('rpl', 'Rekayasa Perangkat Lunak (RPL)'),
                    ('tbsm', 'Teknik dan Bisnis Sepeda Motor (TBSM)'),
                ],
                'genders': [
                    ('male', 'Laki-laki'),
                    ('female', 'Perempuan'),
                ],
                'active_step': 'daftar',
            })
        except Exception as e:
            errors = [f'Terjadi kesalahan: {str(e)}']
            return request.render('plugins_website_lsp.signup_template', {
                'errors': errors,
                'form_data': post,
                'schools': [
                    ('smk_negeri_1_rembang', 'SMK Negeri 1 Rembang'),
                    ('other', 'Sekolah Lain'),
                ],
                'majors_smk': [
                    ('bdp', 'Bisnis Daring dan Pemasaran (BDP)'),
                    ('rpl', 'Rekayasa Perangkat Lunak (RPL)'),
                    ('tbsm', 'Teknik dan Bisnis Sepeda Motor (TBSM)'),
                ],
                'genders': [
                    ('male', 'Laki-laki'),
                    ('female', 'Perempuan'),
                ],
                'active_step': 'daftar',
            })
    
    def _is_valid_email(self, email):
        """Validate email format"""
        pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        return re.match(pattern, email) is not None


class LSPWebsite(Website):
    
    @http.route('/', type='http', auth="public", website=True, sitemap=True)
    def index(self, **kw):
        user = request.env.user
        if user and not user._is_public():
            student = request.env['lsp.student'].sudo().search([('user_id', '=', user.id)], limit=1)
            if student:
                return request.redirect(self._get_student_redirect_url(student))
        return super(LSPWebsite, self).index(**kw)

    def _get_student_redirect_url(self, student):
        if student.state in ['draft', 'submitted']:
            return '/my/registrasi/dokumen'
        elif student.state == 'verified':
            payment_state = getattr(student, 'payment_state', 'no_invoice')
            if payment_state == 'paid':
                return '/portal/ujian'
            else:
                return '/my/registrasi/dokumen'
        return '/my/registrasi/dokumen'


class LSPCustomerPortal(CustomerPortal):
    
    @http.route(['/my', '/my/home'], type='http', auth="user", website=True)
    def home(self, **kw):
        user = request.env.user
        student = request.env['lsp.student'].sudo().search([('user_id', '=', user.id)], limit=1)
        if student:
            if student.state in ['draft', 'submitted']:
                return request.redirect('/my/registrasi/dokumen')
            elif student.state == 'verified':
                payment_state = getattr(student, 'payment_state', 'no_invoice')
                if payment_state == 'paid':
                    return request.redirect('/portal/ujian')
                else:
                    return request.redirect('/my/registrasi/dokumen')
        return super(LSPCustomerPortal, self).home(**kw)

