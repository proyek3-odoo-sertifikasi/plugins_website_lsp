# -*- coding: utf-8 -*-
from odoo import http
from odoo.http import request
import datetime


class LSPPortalController(http.Controller):

    @http.route('/portal/ujian', type='http', auth='public', website=True)
    def portal_ujian(self, **kwargs):
        user = request.env.user
        if not user or user._is_public():
            return request.redirect('/web/login?redirect=%s' % request.httprequest.path)

        student = self._get_student_for_user(user)
        if not student:
            return request.redirect('/web/signup')

        # Find locked assignment line for this student from management asesor
        penugasan_line = request.env['lsp.penugasan.line'].sudo().search([
            ('asesi_ids', 'in', student.id),
            ('state', '=', 'dikunci')
        ], limit=1)

        active_step = self._get_active_step(student, penugasan_line)
        if active_step in ['daftar', 'syarat', 'bayar']:
            return request.redirect('/my/registrasi/dokumen')
        elif active_step == 'hasil':
            return request.redirect('/portal/hasil')

        is_scheduled = bool(penugasan_line)
        is_exam_time = False
        tanggal_display = ""
        waktu_display = ""
        ruangan = ""
        asesor_name = ""
        skema = ""
        
        survey_url = "#"
        if is_scheduled:
            penugasan = penugasan_line.penugasan_id
            jadwal = penugasan.jadwal_id
            
            tanggal_display = penugasan.tanggal_penugasan.strftime('%d %B %Y') if penugasan.tanggal_penugasan else ""
            ruangan = penugasan_line.ruangan or "-"
            asesor_name = penugasan_line.asesor_id.name if penugasan_line.asesor_id else "-"
            skema = penugasan.skema_display or (jadwal.skema_id.name if (jadwal and jadwal.skema_id) else "-")

            if jadwal and jadwal.skema_id and jadwal.skema_id.survey_id:
                survey_rec = jadwal.skema_id.survey_id
                survey_url = f"/survey/start/{survey_rec.access_token}" if survey_rec.access_token else f"/survey/start/{survey_rec.id}"

            # Look up specific time slot for the student
            slot = request.env['lsp.slot.waktu'].sudo().search([
                ('penugasan_line_id', '=', penugasan_line.id),
                ('asesi_ids', 'in', student.id)
            ], limit=1)

            import pytz
            user_tz = pytz.timezone(request.env.user.tz or 'Asia/Jakarta')
            current_time = datetime.datetime.now(pytz.utc).astimezone(user_tz)
            current_date = current_time.date()
            current_hour = current_time.hour + current_time.minute / 60.0

            if slot:
                waktu_display = f"{slot.waktu_display} WIB"
                
                # Check if current time is within slot time on the scheduled date
                if penugasan.tanggal_penugasan == current_date:
                    if slot.jam_mulai <= current_hour <= slot.jam_selesai:
                        is_exam_time = True
            else:
                if jadwal:
                    waktu_display = f"{jadwal.waktu_mulai_display} - {jadwal.waktu_selesai_display} WIB"
                    
                    # Check if current time is within scheduling hours
                    if penugasan.tanggal_penugasan == current_date:
                        if jadwal.waktu_mulai <= current_hour <= jadwal.waktu_selesai:
                            is_exam_time = True

        values = {
            'student': student,
            'is_scheduled': is_scheduled,
            'tanggal_display': tanggal_display,
            'waktu_display': waktu_display,
            'ruangan': ruangan,
            'asesor_name': asesor_name,
            'skema': skema,
            'active_step': active_step,
            'is_exam_time': is_exam_time,
            'survey_url': survey_url,
        }
        return request.render('plugins_website_lsp.portal_ujian_template', values)

    @http.route('/portal/hasil', type='http', auth='public', website=True)
    def portal_hasil(self, **kwargs):
        user = request.env.user
        if not user or user._is_public():
            return request.redirect('/web/login?redirect=%s' % request.httprequest.path)

        student = self._get_student_for_user(user)
        if not student:
            return request.redirect('/web/signup')

        penugasan_line = request.env['lsp.penugasan.line'].sudo().search([
            ('asesi_ids', 'in', student.id),
            ('state', '=', 'dikunci')
        ], limit=1)

        active_step = self._get_active_step(student, penugasan_line)
        if active_step in ['daftar', 'syarat', 'bayar']:
            return request.redirect('/my/registrasi/dokumen')
        elif active_step == 'ujian':
            return request.redirect('/portal/ujian')

        is_assessed = False
        result_status = "pending" # pending, kompeten, tidak_kompeten
        assessment = request.env['lsp.hasil.asesmen'].sudo().search([
            ('student_id', '=', student.id)
        ], limit=1)

        certificate = False
        if assessment and assessment.state == 'selesai':
            is_assessed = True
            if assessment.status_kelulusan == 'lulus':
                result_status = "kompeten"
                certificate = request.env['lsp.sertifikasi'].sudo().search([
                    ('asesmen_id', '=', assessment.id)
                ], limit=1)
            else:
                result_status = "tidak_lulus"

        values = {
            'student': student,
            'active_step': active_step,
            'is_assessed': is_assessed,
            'result_status': result_status,
            'assessment': assessment,
            'certificate': certificate,
        }
        return request.render('plugins_website_lsp.portal_hasil_template', values)

    def _get_student_for_user(self, user):
        return request.env['lsp.student'].sudo().search([
            ('user_id', '=', user.id)
        ], limit=1)

    def _get_active_step(self, student, penugasan_line):
        if not student:
            return 'daftar'
        if student.state in ['draft', 'submitted']:
            return 'syarat'
        elif student.state == 'verified':
            payment_state = getattr(student, 'payment_state', 'no_invoice')
            if payment_state == 'paid':
                assessment = request.env['lsp.hasil.asesmen'].sudo().search([
                    ('student_id', '=', student.id)
                ], limit=1)
                if assessment:
                    return 'hasil'
                return 'ujian'
            return 'bayar'
        return 'daftar'
