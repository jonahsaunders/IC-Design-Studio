import unittest
from icstudio.model import clone
from icstudio.release_acceptance import TASKS,blockers


class ConsumerAcceptanceTests(unittest.TestCase):
    def test_optional_timing_cannot_reuse_another_package_or_incomplete_task(self):
        report=self.report()
        sample=dict(package_sha256='b'*64)
        report['attempts']={'digital':[sample]}
        self.assertTrue(blockers(report))
        sample.update(seconds=1.5)
        self.assertFalse(blockers(report))
        sample.update(package_sha256='c'*64)
        self.assertTrue(blockers(report))
        sample.update(seconds=float('nan'),package_sha256='b'*64)
        self.assertTrue(blockers(report))

    def report(self):
        return dict(acceptance_schema=1,build=dict(frozen=True,dirty=False,commit='a'*40),
            package=dict(name='installer.exe',sha256='b'*64),host_class='consumer',
            consumer_platform='windows',environment_notes='Consumer laptop and two mixed-scale monitors',
            display='windows',screens=[dict(scale=1)],automated=dict(status='passed'),
            observations=[dict(id=key,status='Passed',notes='Verified publisher' if key=='publisher' else '') for key in TASKS])

    def test_exact_packages_and_commit(self):
        report=self.report()
        self.assertEqual(blockers(report,'a'*40,'b'*64,'windows'),[])
        for args in [('c'*40,'b'*64,'windows'),('a'*40,'c'*64,'windows'),('a'*40,'b'*64,'ubuntu')]:
            self.assertTrue(blockers(report,*args))

    def test_signing_note_is_required_on_the_native_form_and_for_release(self):
        report = self.report()
        publisher = next(row for row in report['observations'] if row['id'] == 'publisher')
        publisher['notes'] = '   '
        self.assertTrue(any('publisher' in reason for reason in blockers(report)))
        report.update(consumer_platform='ubuntu', display='wayland')
        self.assertEqual(blockers(report), [])

    def test_no_partial_or_hosted_acceptance(self):
        base=self.report()
        for key,value in [('observations',base['observations'][:-1]),('host_class','hosted'),
                          ('display','offscreen'),('environment_notes',''),('screens',[]),
                          ('build',dict(frozen=False,dirty=False,commit='a'*40)),
                          ('automated',dict(status='failed')),('package',None)]:
            report=clone(base);report[key]=value
            with self.subTest(key=key):self.assertTrue(blockers(report))
        for status in ('Not run','Failed','Blocked'):
            report=clone(base);report['observations'][0]['status']=status
            self.assertTrue(blockers(report))
        report=clone(base);report['observations'][-1]=report['observations'][0]
        self.assertTrue(blockers(report))
        report=clone(base);report['consumer_platform']='ubuntu'
        self.assertTrue(blockers(report))
        report=clone(base);report['os']='Windows Server 2022'
        self.assertTrue(blockers(report))
