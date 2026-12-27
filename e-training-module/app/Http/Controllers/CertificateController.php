<?php
namespace App\Http\Controllers;
use App\Models\Certificate;
use App\Services\CertificationService;
use Illuminate\Http\RedirectResponse;
use Illuminate\Http\Request;
use Illuminate\View\View;
class CertificateController extends Controller
{
    public function index(Request $request): View
    {
        $certificates = $request->user()->isAdmin()
            ? Certificate::with(['user','course'])->latest('issued_at')->paginate(25)
            : $request->user()->certificates()->with('course')->latest('issued_at')->paginate(25);
        return view('certificates.index', compact('certificates'));
    }
    public function show(Request $request, Certificate $certificate): View
    {
        $this->authorize('view', $certificate);
        $certificate->load(['user','course']);
        return view('certificates.show', compact('certificate'));
    }
    /** Public verification by certificate number (route-model bound). */
    public function verify(Certificate $certificate): View
    {
        $certificate->load(['user','course']);
        return view('certificates.show', ['certificate' => $certificate, 'public' => true]);
    }
    public function claim(Request $request, CertificationService $certs): RedirectResponse
    {
        $request->validate(['enrollment_id' => ['required', 'integer']]);
        $enrollment = $request->user()->enrollments()->findOrFail($request->integer('enrollment_id'));
        try {
            $certificate = $certs->issueCertificate($enrollment);
        } catch (\RuntimeException $e) {
            return back()->withErrors(['certificate' => $e->getMessage()]);
        }
        return redirect()->route('certificates.show', $certificate)->with('status', 'Certificate issued.');
    }
}
