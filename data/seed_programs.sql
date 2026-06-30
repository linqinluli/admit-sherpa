-- admit-sherpa 预填充示例项目数据
-- 涵盖热门 CS/DS 硕士项目，每条带 source_url 指向官网
-- last_verified 设为初始化日期，后续由 Agent 联网复核

-- programs 表结构（建表逻辑在 program_db.py 中，此处仅 INSERT）
-- 字段: university, program_name, degree, department, deadline, deadline_year,
--       toefl_min, ielts_min, gre_required, gre_notes, tuition, program_url,
--       source_url, last_verified, notes

INSERT INTO programs
    (university, program_name, degree, department, deadline, deadline_year,
     toefl_min, ielts_min, gre_required, gre_notes, tuition, program_url,
     source_url, last_verified, notes)
VALUES
-- CMU
('Carnegie Mellon University', 'MS in Computer Science', 'MS', 'School of Computer Science',
 '2024-12-13', 2025,
 100, 7.5, 'optional', 'GRE optional for Fall 2025 applicants',
 '$55,000/年', 'https://csd.cmu.edu/academics/masters',
 'https://csd.cmu.edu/academics/masters', '2024-06-01',
 '顶尖CS项目，以系统和AI方向著称，录取竞争激烈'),

-- Stanford
('Stanford University', 'MS in Computer Science', 'MS', 'Department of Computer Science',
 '2024-12-05', 2025,
 100, 7.0, 'not_required', 'GRE not required for Fall 2025',
 '$65,127/年', 'https://cs.stanford.edu/academics/admissions/masters',
 'https://cs.stanford.edu/academics/admissions/masters', '2024-06-01',
 '硅谷顶尖项目，偏研究和创业方向'),

-- MIT
('Massachusetts Institute of Technology', 'MEng in Electrical Engineering and Computer Science', 'MEng', 'EECS',
 '2024-12-15', 2025,
 100, 7.5, 'not_required', 'GRE not required',
 '$57,990/年', 'https://www.eecs.mit.edu/academics/graduate-programs/',
 'https://www.eecs.mit.edu/academics/graduate-programs/', '2024-06-01',
 '仅限MIT内部EECS本科生申请，外部学生通常申请MS未开放'),

-- UC Berkeley
('University of California, Berkeley', 'MS in Computer Science', 'MS', 'EECS',
 '2024-12-08', 2025,
 90, 7.0, 'not_accepted', 'GRE not accepted for Fall 2025',
 '$38,706/年(国际生)', 'https://eecs.berkeley.edu/academics/graduate/programs/',
 'https://eecs.berkeley.edu/academics/graduate/programs/', '2024-06-01',
 '偏研究导向，通常需联系导师，较少录取纯MS'),

-- UIUC
('University of Illinois Urbana-Champaign', 'Master of Computer Science (MCS)', 'MCS', 'Computer Science',
 '2024-10-01(春)/2025-01-15(秋)', 2025,
 79, 6.5, 'not_required', 'GRE not required',
 '$34,664/年', 'https://cs.illinois.edu/academics/graduate/professional-mcs',
 'https://cs.illinois.edu/academics/graduate/professional-mcs', '2024-06-01',
 '提供在线和在校两种模式，课程导向偏工程实践'),

-- Columbia
('Columbia University', 'MS in Computer Science', 'MS', 'Computer Science',
 '2025-01-15', 2025,
 101, 7.5, 'optional', 'GRE optional for Spring/Fall 2025',
 '$74,304/年', 'https://www.cs.columbia.edu/graduate/admissions/',
 'https://www.cs.columbia.edu/graduate/admissions/', '2024-06-01',
 '纽约市位置优势，课程选择灵活，AI/ML方向热门'),

('Columbia University', 'MS in Data Science', 'MS', 'Data Science Institute',
 '2025-01-15', 2025,
 100, 7.0, 'optional', 'GRE optional',
 '$74,304/年', 'https://datascience.columbia.edu/education/masters-programs/ms-in-data-science/',
 'https://datascience.columbia.edu/education/masters-programs/ms-in-data-science/', '2024-06-01',
 '跨学科项目，含机器学习、数据挖掘等核心课程'),

-- UPenn
('University of Pennsylvania', 'Master of Computer and Information Technology (MCIT)', 'MCIT', 'Computer and Information Science',
 '2025-01-15', 2025,
 100, 7.5, 'optional', 'GRE optional',
 '$46,968/年', 'https://onlinelearning.seas.upenn.edu/masters/',
 'https://onlinelearning.seas.upenn.edu/masters/', '2024-06-01',
 '专为非CS背景学生设计，适合转码申请者'),

-- Cornell
('Cornell University', 'Master of Engineering in Computer Science', 'MEng', 'Computer Science',
 '2025-01-15', 2025,
 100, 7.0, 'optional', 'GRE optional',
 '$66,934/年', 'https://www.cs.cornell.edu/masters',
 'https://www.cs.cornell.edu/masters', '2024-06-01',
 '工程硕士偏实践，有一学期项目课程'),

-- Georgia Tech
('Georgia Institute of Technology', 'MS in Computer Science', 'MS', 'College of Computing',
 '2025-01-15', 2025,
 100, 7.5, 'not_required', 'GRE not required',
 '$36,134/年', 'https://www.cc.gatech.edu/academics/degree-programs/masters/mscs',
 'https://www.cc.gatech.edu/academics/degree-programs/masters/mscs', '2024-06-01',
 '提供Computing Systems/Interactive Intelligence/Machine Learning三个Specialization'),

-- Michigan
('University of Michigan, Ann Arbor', 'MS in Computer Science and Engineering', 'MS', 'Computer Science and Engineering',
 '2025-01-15', 2025,
 84, 6.5, 'not_required', 'GRE not required',
 '$31,812/年', 'https://cse.engin.umich.edu/academics/graduate/admissions/',
 'https://cse.engin.umich.edu/academics/graduate/admissions/', '2024-06-01',
 '性价比高的公立名校，系统与嵌入式方向强'),

-- UCLA
('University of California, Los Angeles', 'MS in Computer Science', 'MS', 'Computer Science',
 '2025-01-01', 2025,
 100, 7.0, 'not_accepted', 'GRE not accepted for Fall 2025',
 '$34,038/年', 'https://www.cs.ucla.edu/graduate-program/',
 'https://www.cs.ucla.edu/graduate-program/', '2024-06-01',
 '洛杉矶位置佳，AI/系统和网络方向突出'),

-- NYU
('New York University', 'MS in Computer Science', 'MS', 'Courant Institute',
 '2025-01-05', 2025,
 100, 7.0, 'not_required', 'GRE not required',
 '$58,858/年', 'https://cs.nyu.edu/home/master/admission.html',
 'https://cs.nyu.edu/home/master/admission.html', '2024-06-01',
 'Courant学院理论CS强，也提供数据科学方向'),

('New York University', 'MS in Data Science', 'MS', 'Center for Data Science',
 '2025-01-05', 2025,
 100, 7.0, 'not_required', 'GRE not required',
 '$58,858/年', 'https://datascience.stern.nyu.edu/',
 'https://datascience.stern.nyu.edu/', '2024-06-01',
 '含Capstone项目，与纽约企业合作紧密'),

-- Duke
('Duke University', 'MS in Computer Science', 'MS', 'Computer Science',
 '2025-01-15', 2025,
 90, 7.0, 'optional', 'GRE optional',
 '$64,270/年', 'https://cs.duke.edu/graduate/ms',
 'https://cs.duke.edu/graduate/ms', '2024-06-01',
 '小班教学，提供论文和非论文两种方向'),

-- USC
('University of Southern California', 'MS in Computer Science', 'MS', 'Computer Science',
 '2024-12-15', 2025,
 90, 6.5, 'not_required', 'GRE not required',
 '$40,704/年', 'https://www.cs.usc.edu/graduate/',
 'https://www.cs.usc.edu/graduate/', '2024-06-01',
 '提供General CS/AI/数据科学/安全等多个方向，招生规模大'),

-- CMU MISM
('Carnegie Mellon University', 'MS in Information Systems Management (MISM)', 'MS', 'Heinz College',
 '2025-01-10', 2025,
 100, 7.0, 'accepted', 'GRE accepted but optional, GMAT also accepted',
 '$54,880/年', 'https://www.heinz.cmu.edu/programs/information-systems-management-master',
 'https://www.heinz.cmu.edu/programs/information-systems-management-master', '2024-06-01',
 '含12个月和16个月两种模式，偏数据分析与信息系统管理'),

-- Northwestern
('Northwestern University', 'MS in Computer Science', 'MS', 'Computer Science',
 '2025-01-15', 2025,
 95, 7.0, 'optional', 'GRE optional',
 '$60,168/年', 'https://www.mccormick.northwestern.edu/computer-science/academics/graduate/',
 'https://www.mccormick.northwestern.edu/computer-science/academics/graduate/', '2024-06-01',
 '提供课程型和研究型两种方向'),

-- UW Madison
('University of Wisconsin-Madison', 'MS in Computer Sciences', 'MS', 'Computer Sciences',
 '2024-12-15', 2025,
 92, 7.0, 'not_required', 'GRE not required',
 '$31,714/年', 'https://www.cs.wisc.edu/graduate/prospective-students/',
 'https://www.cs.wisc.edu/graduate/prospective-students/', '2024-06-01',
 '偏研究导向，系统/架构/数据库方向历史悠久'),

-- UCSD
('University of California, San Diego', 'MS in Computer Science and Engineering', 'MS', 'Computer Science and Engineering',
 '2025-01-08', 2025,
 85, 7.0, 'not_accepted', 'GRE not accepted for Fall 2025',
 '$34,257/年', 'https://cse.ucsd.edu/graduate/admissions',
 'https://cse.ucsd.edu/graduate/admissions', '2024-06-01',
 'AI/系统/生物信息方向强，靠近硅谷')
;
